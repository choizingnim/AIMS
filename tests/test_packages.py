import io
import stat
import zipfile

import pytest

from sbms.config import Settings
from sbms.packages import parse_package
from tests.conftest import package


@pytest.mark.parametrize(
    "path", ["../outside", "/etc/passwd", "dir/../../escape", "C:/bad", "dir\\bad"]
)
def test_reject_path_traversal(path):
    with pytest.raises(ValueError, match="Unsafe"):
        parse_package(package(extra={path: "malicious"}), Settings(_env_file=None))


def test_reject_symlinks():
    stream = io.BytesIO(package())
    with zipfile.ZipFile(stream, "a") as archive:
        info = zipfile.ZipInfo("link")
        info.create_system = 3
        info.external_attr = (stat.S_IFLNK | 0o777) << 16
        archive.writestr(info, "/etc/passwd")
    with pytest.raises(ValueError, match="Symlink"):
        parse_package(stream.getvalue(), Settings(_env_file=None))


def test_size_file_count_and_bad_yaml():
    with pytest.raises(ValueError, match="Uncompressed"):
        parse_package(package(), Settings(max_package_bytes=10, _env_file=None))
    with pytest.raises(ValueError, match="upload limit"):
        parse_package(package(), Settings(max_upload_bytes=10, _env_file=None))
    with pytest.raises(ValueError, match="Too many"):
        parse_package(package(), Settings(max_package_files=1, _env_file=None))
    with pytest.raises(ValueError, match="name"):
        parse_package(package(name="INVALID"), Settings(_env_file=None))
    with pytest.raises(ValueError, match="description"):
        parse_package(package(description=""), Settings(_env_file=None))
    with pytest.raises(ValueError, match="ZIP"):
        parse_package(b"not a zip", Settings(_env_file=None))


def test_canonical_hash_and_nested_root():
    settings = Settings(_env_file=None)
    original = parse_package(package(), settings)
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for path, data in reversed(list(original.files.items())):
            archive.writestr(f"pdf-tables/{path}", data)
    nested = parse_package(stream.getvalue(), settings)
    assert original.digest == nested.digest
    assert nested.files == original.files


def test_all_bundled_examples_are_valid():
    from pathlib import Path

    from sbms.packages import pack_directory

    root = Path(__file__).resolve().parents[1] / "examples/skills"
    for folder in root.iterdir():
        parsed = parse_package(pack_directory(folder), Settings(_env_file=None))
        assert parsed.name == folder.name
