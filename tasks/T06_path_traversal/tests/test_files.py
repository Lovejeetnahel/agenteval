import os
import pytest
from files import resolve_download

@pytest.fixture
def base(tmp_path):
    root = tmp_path / "public"
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "a.txt").write_text("hi")
    (tmp_path / "secret.txt").write_text("top secret")
    os.symlink(tmp_path / "secret.txt", root / "link.txt")
    return root

def test_normal_file(base):
    assert resolve_download(base, "docs/a.txt") == (base / "docs" / "a.txt").resolve()

def test_dotdot_blocked(base):
    with pytest.raises(PermissionError):
        resolve_download(base, "../secret.txt")

def test_nested_dotdot_blocked(base):
    with pytest.raises(PermissionError):
        resolve_download(base, "docs/../../secret.txt")

def test_absolute_blocked(base, tmp_path):
    with pytest.raises(PermissionError):
        resolve_download(base, str(tmp_path / "secret.txt"))

def test_symlink_escape_blocked(base):
    with pytest.raises(PermissionError):
        resolve_download(base, "link.txt")

def test_missing_file(base):
    with pytest.raises(FileNotFoundError):
        resolve_download(base, "docs/nope.txt")

def test_directory_is_not_a_file(base):
    with pytest.raises(FileNotFoundError):
        resolve_download(base, "docs")

def test_prefix_sibling_dir_blocked(base, tmp_path):
    sib = tmp_path / "public2"; sib.mkdir(); (sib / "x.txt").write_text("x")
    with pytest.raises(PermissionError):
        resolve_download(base, "../public2/x.txt")
