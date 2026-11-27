"""Render fixed homepage artwork from a locally licensed Nasalization font.

Run manually: uv run --no-project --with fonttools --with uharfbuzz python
scripts/render_home_typography.py "/path/to/Nasalization Rg.otf"
The font stays outside the application; only complete outlined compositions ship.
"""

import re
import sys
from functools import lru_cache
from html import escape, unescape
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

root = Path(__file__).resolve().parents[1]
source = root / "src/sbms/static"
output = source / "home-type"
output.mkdir(exist_ok=True)
font_path = Path(sys.argv[1])
font = TTFont(font_path)
shaper = hb.Font(hb.Face(font_path.read_bytes()))
upem = shaper.face.upem
glyphs = font.getGlyphSet()
order = font.getGlyphOrder()
ascender = font["hhea"].ascent
descender = font["hhea"].descent


@lru_cache(None)
def shape(text):
    buffer = hb.Buffer()
    buffer.add_str(text)
    buffer.guess_segment_properties()
    hb.shape(shaper, buffer)
    return buffer.glyph_infos, buffer.glyph_positions


def width(text):
    return sum(position.x_advance for position in shape(text)[1])


def balanced_lines(text, maximum):
    words = text.split()
    lines = 1
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if width(candidate) > maximum:
            lines += 1
            current = word
        else:
            current = candidate
    target = (width(text) - (lines - 1) * width(" ")) / lines

    @lru_cache(None)
    def solve(start, remaining):
        if not remaining:
            return (0, []) if start == len(words) else (float("inf"), [])
        best = (float("inf"), [])
        for end in range(start + 1, len(words) - remaining + 2):
            line = " ".join(words[start:end])
            line_width = width(line)
            if line_width > maximum:
                break
            cost, rest = solve(end, remaining - 1)
            cost += (line_width - target) ** 2
            if cost < best[0]:
                best = (cost, [line, *rest])
        return best

    return solve(0, lines)[1]


def render(name, text, *, max_em=None, line_height=1.25, color="#101012"):
    canvas_width = max_em * upem if max_em else width(text) + 0.08 * upem
    lines = balanced_lines(text, canvas_width) if max_em else [text]
    line_step = line_height * upem
    canvas_height = len(lines) * line_step
    baseline = (line_step - ascender + descender) / 2 + ascender
    pen = SVGPathPen(glyphs)
    for index, line in enumerate(lines):
        infos, positions = shape(line)
        x = (canvas_width - width(line)) / 2
        y = baseline + index * line_step
        for info, position in zip(infos, positions, strict=True):
            glyphs[order[info.codepoint]].draw(
                TransformPen(pen, (1, 0, 0, -1, x + position.x_offset, y - position.y_offset))
            )
            x += position.x_advance
    # One combined path represents the complete text, never a reusable glyph set.
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {canvas_width:g} {canvas_height:g}"><title>{escape(text)}</title><path fill="{color}" d="{pen.getCommands()}"/></svg>\n'
    (output / f"{name}.svg").write_text(svg)
    print(f"{name}: {len(lines)} lines, {canvas_width / upem:.3f} em wide")


markup = (source / "index.html").read_text()
hero = re.search(r'<div class="home-hero">(.*?)</div>', markup, re.S).group(1)


def content(tag):
    inner = re.search(f"<{tag}[^>]*>(.*?)</{tag}>", hero, re.S).group(1)
    return unescape(re.sub(r"<[^>]+>", "", inner)).strip()


title, paragraph = content("h2"), content("p")
render("title", title)
render("title-mobile", title, max_em=16)
for name, em, spacing in [
    ("intro", 64, 1.65),
    ("intro-medium", 48, 1.55),
    ("intro-mobile", 27, 1.6),
    ("intro-small", 24, 1.45),
]:
    render(name, paragraph, max_em=em, line_height=spacing, color="#28282c")
for label in ["Skills", "MCP", "Agents", "Assets"]:
    render(label.lower(), label, color="#111113")
