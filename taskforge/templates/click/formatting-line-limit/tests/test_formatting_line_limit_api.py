from click.formatting import wrap_text


def test_max_lines_truncates_and_appends_default_placeholder() -> None:
    result = wrap_text("alpha beta gamma", width=10, max_lines=1)

    assert result == "alpha..."
    assert len(result) <= 10


def test_custom_placeholder_is_used_within_width() -> None:
    result = wrap_text("alpha beta gamma", width=12, max_lines=1, placeholder="~")

    assert result == "alpha beta~"
    assert len(result) <= 12
