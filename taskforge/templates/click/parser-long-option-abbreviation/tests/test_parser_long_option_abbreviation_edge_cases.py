import pytest

import click
from click.exceptions import NoSuchOption
from click.parser import _OptionParser


def _parser(*, allow_abbrev: bool = False) -> _OptionParser:
    ctx = click.Context(click.Command("test"))
    parser = _OptionParser(ctx, allow_abbrev=allow_abbrev)
    click.Option(["--color"], is_flag=True).add_to_parser(parser, ctx)
    click.Option(["--config"], type=str).add_to_parser(parser, ctx)
    return parser


def test_default_rejects_prefixes_but_accepts_exact_options() -> None:
    parser = _parser()

    with pytest.raises(NoSuchOption):
        parser.parse_args(["--col"])

    values, _, _ = parser.parse_args(["--color"])
    assert values["color"] is True


def test_ambiguous_prefix_reports_only_matching_options() -> None:
    parser = _parser(allow_abbrev=True)

    with pytest.raises(NoSuchOption) as exc_info:
        parser.parse_args(["--co"])

    assert set(exc_info.value.possibilities or []) == {"--color", "--config"}
