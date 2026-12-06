from pathlib import Path

import pytest

from click.utils import open_file


def test_write_mode_creates_nested_parent_directories(tmp_path: Path) -> None:
    target = tmp_path / "reports" / "monthly" / "summary.txt"

    with open_file(target, mode="w", create_parent_dirs=True) as file:
        file.write("ready")

    assert target.read_text() == "ready"


def test_default_does_not_create_missing_parent_directories(tmp_path: Path) -> None:
    target = tmp_path / "reports" / "summary.txt"

    with pytest.raises(FileNotFoundError):
        open_file(target, mode="w")

    assert not target.parent.exists()
