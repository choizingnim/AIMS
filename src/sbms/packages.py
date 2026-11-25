import hashlib
import io
import re
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

import yaml

from sbms.config import Settings

NAME = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


@dataclass
class Package:
    name: str
    description: str
    instructions: str
    metadata: dict
    digest: str
    files: dict[str, bytes]
    archive: bytes


def parse_package(data: bytes, settings: Settings) -> Package:
    if len(data) > settings.max_upload_bytes:
        raise ValueError("Compressed package exceeds upload limit")
    files = {}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > settings.max_package_files:
                raise ValueError("Too many files in package")
            if sum(item.file_size for item in entries) > settings.max_package_bytes:
                raise ValueError("Uncompressed package exceeds limit")
            seen = set()
            for item in entries:
                path = PurePosixPath(item.filename)
                if (
                    path.is_absolute()
                    or ".." in path.parts
                    or "\\" in item.filename
                    or ":" in item.filename
                    or "\x00" in item.filename
                ):
                    raise ValueError("Unsafe archive path")
                if stat.S_ISLNK(item.external_attr >> 16):
                    raise ValueError("Symlinks are not supported")
                if item.is_dir():
                    continue
                name = str(path)
                if name in seen:
                    raise ValueError("Duplicate archive path")
                seen.add(name)
                files[name] = archive.read(item)
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
        raise ValueError("Invalid or unsupported ZIP archive") from exc
    if "SKILL.md" not in files:
        roots = {name.split("/")[0] for name in files}
        if len(roots) == 1:
            root = next(iter(roots))
            if f"{root}/SKILL.md" in files:
                files = {name[len(root) + 1 :]: value for name, value in files.items()}
    if "SKILL.md" not in files:
        raise ValueError("Package must contain SKILL.md at its root or inside one root folder")
    try:
        doc = files["SKILL.md"].decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError("SKILL.md must be UTF-8") from exc
    match = re.match(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)(.*)\Z", doc, re.S)
    if not match:
        raise ValueError("SKILL.md requires YAML frontmatter")
    try:
        metadata = yaml.safe_load(match[1])
    except yaml.YAMLError as exc:
        raise ValueError("Invalid YAML frontmatter") from exc
    if not isinstance(metadata, dict):
        raise ValueError("Frontmatter must be an object")
    name, description = metadata.get("name"), metadata.get("description")
    if not isinstance(name, str) or not NAME.fullmatch(name) or len(name) > 64:
        raise ValueError("name must be 1–64 lowercase letters/digits with single hyphens")
    if not isinstance(description, str) or not description.strip() or len(description) > 1024:
        raise ValueError("description must contain 1–1024 characters")
    extra = metadata.get("metadata", {})
    if not isinstance(extra, dict) or any(
        not isinstance(k, str) or not isinstance(v, str) for k, v in extra.items()
    ):
        raise ValueError("metadata must map strings to strings")
    for field in ("license", "compatibility", "allowed-tools"):
        if field in metadata and not isinstance(metadata[field], str):
            raise ValueError(f"{field} must be a string")
    if len(metadata.get("compatibility", "")) > 500:
        raise ValueError("compatibility must not exceed 500 characters")
    # Reject YAML types (dates, sets, aliases with cycles) that cannot round-trip as JSON.
    import json

    try:
        json.dumps(metadata, allow_nan=False)
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("Frontmatter must contain JSON-compatible values") from exc
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, body in sorted(files.items()):
            info = zipfile.ZipInfo(path, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, body)
    canonical = output.getvalue()
    return Package(
        name,
        description.strip(),
        match[2],
        metadata,
        hashlib.sha256(canonical).hexdigest(),
        files,
        canonical,
    )


def save_package(package: Package, settings: Settings) -> Path:
    from uuid import uuid4

    folder = settings.data_dir / "packages"
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{package.digest}.zip"
    if not target.exists():
        temporary = folder / f".{uuid4()}.tmp"
        try:
            temporary.write_bytes(package.archive)
            temporary.replace(target)
        finally:
            temporary.unlink(missing_ok=True)
    return target


def pack_directory(directory: Path) -> bytes:
    if not directory.is_dir():
        raise ValueError("Expected a skill directory")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(directory.rglob("*")):
            if path.is_symlink():
                raise ValueError("Symlinks are not supported")
            if path.is_file():
                archive.write(path, path.relative_to(directory).as_posix())
    return stream.getvalue()
