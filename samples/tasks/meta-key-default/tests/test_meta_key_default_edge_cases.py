import pytest

from click import Command, Context
from click.decorators import pass_meta_key


def test_existing_none_is_not_replaced_by_default() -> None:
    @pass_meta_key("tenant", default="public")
    def callback(value: object) -> object:
        return value

    ctx = Context(Command("test"))
    ctx.meta["tenant"] = None
    with ctx:
        result = callback()

    assert result is None


def test_missing_key_without_default_still_raises_key_error() -> None:
    @pass_meta_key("tenant")
    def callback(value: object) -> object:
        return value

    with Context(Command("test")):
        with pytest.raises(KeyError, match="tenant"):
            callback()


def test_generated_decorator_docstring_describes_the_passed_value() -> None:
    decorator = pass_meta_key("tenant")

    assert decorator.__doc__ is not None
    assert "tenant" in decorator.__doc__
    assert "first argument" in decorator.__doc__
