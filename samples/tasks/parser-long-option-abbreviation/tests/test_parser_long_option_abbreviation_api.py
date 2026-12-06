import click

from click.parser import _OptionParser


def _parser(*, allow_abbrev: bool) -> _OptionParser:
    ctx = click.Context(click.Command("test"))
    parser = _OptionParser(ctx, allow_abbrev=allow_abbrev)
    click.Option(["--color"], is_flag=True).add_to_parser(parser, ctx)
    click.Option(["--config"], type=str).add_to_parser(parser, ctx)
    return parser


def test_unique_long_option_prefix_is_resolved() -> None:
    values, args, _ = _parser(allow_abbrev=True).parse_args(["--col"])

    assert values["color"] is True
    assert args == []


def test_abbreviated_option_with_explicit_value_is_resolved() -> None:
    values, args, _ = _parser(allow_abbrev=True).parse_args(["--conf=settings.toml"])

    assert values["config"] == "settings.toml"
    assert args == []
