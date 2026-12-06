import pytest

from click._compat import term_len
from click.formatting import wrap_text


def test_max_lines_are_applied_independently_to_paragraphs() -> None:
    result = wrap_text(
        "alpha beta gamma\n\nred blue green",
        width=10,
        max_lines=1,
        preserve_paragraphs=True,
    )

    assert result == "alpha...\n\nred..."


def test_ansi_sequences_do_not_count_toward_the_line_width() -> None:
    result = wrap_text("\x1b[31malpha beta gamma\x1b[0m", width=10, max_lines=1)

    assert "\x1b[31m" in result
    assert result.endswith("...")
    assert term_len(result) <= 10


@pytest.mark.parametrize("max_lines", [0, -1])
def test_non_positive_max_lines_are_rejected(max_lines: int) -> None:
    with pytest.raises(ValueError, match="max_lines must be a positive integer"):
        wrap_text("alpha beta", width=10, max_lines=max_lines)
