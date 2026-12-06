from pathlib import Path

import pytest

from click.utils import open_file


@pytest.mark.parametrize("mode", ["a", "x"])
def test_append_and_exclusive_create_modes_make_parent_directories(
    tmp_path: Path, mode: str
) -> None:
    target = tmp_path / mode / "nested" / "output.txt"

    with open_file(target, mode=mode, create_parent_dirs=True) as file:
        file.write("created")

    assert target.read_text() == "created"


def test_read_mode_never_creates_parent_directories(tmp_path: Path) -> None:
    target = tmp_path / "missing" / "input.txt"

    with pytest.raises(FileNotFoundError):
        open_file(target, mode="r", create_parent_dirs=True)

    assert not target.parent.exists()


def test_atomic_write_keeps_replacement_behavior(tmp_path: Path) -> None:
    target = tmp_path / "atomic" / "nested" / "output.txt"

    with open_file(target, mode="w", atomic=True, create_parent_dirs=True) as file:
        file.write("complete")

    assert target.read_text() == "complete"
