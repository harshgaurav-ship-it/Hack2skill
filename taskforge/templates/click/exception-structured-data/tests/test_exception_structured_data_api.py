import json

from click.exceptions import ClickException


def test_base_exception_exports_json_friendly_fields() -> None:
    error = ClickException("Invalid configuration")

    result = error.to_dict()

    assert result == {
        "type": "ClickException",
        "message": "Invalid configuration",
        "exit_code": 1,
    }
    assert json.loads(json.dumps(result)) == result


def test_subclass_uses_its_formatted_message_and_exit_code() -> None:
    class ConfigError(ClickException):
        exit_code = 7

        def format_message(self) -> str:
            return "Configuration value is missing"

    result = ConfigError("raw internal value").to_dict()

    assert result == {
        "type": "ConfigError",
        "message": "Configuration value is missing",
        "exit_code": 7,
    }
