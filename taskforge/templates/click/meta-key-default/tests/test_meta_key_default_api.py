from click import Command, Context
from click.decorators import pass_meta_key


def test_missing_metadata_uses_the_configured_default() -> None:
    @pass_meta_key("tenant", default="public")
    def callback(value: str) -> str:
        return value

    with Context(Command("test")):
        result = callback()

    assert result == "public"


def test_explicit_none_is_a_valid_default() -> None:
    @pass_meta_key("tenant", default=None)
    def callback(value: object) -> object:
        return value

    with Context(Command("test")):
        result = callback()

    assert result is None
