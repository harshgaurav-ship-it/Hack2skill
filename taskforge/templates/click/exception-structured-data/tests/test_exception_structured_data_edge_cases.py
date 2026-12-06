import io

from click.exceptions import ClickException


def test_export_does_not_mutate_exception_or_change_terminal_output() -> None:
    error = ClickException("Operation failed")
    before = io.StringIO()
    error.show(file=before)

    result = error.to_dict()
    after = io.StringIO()
    error.show(file=after)

    assert result["message"] == "Operation failed"
    assert error.message == "Operation failed"
    assert after.getvalue() == before.getvalue()


def test_nested_subclass_keeps_its_concrete_type_name() -> None:
    class ParentError(ClickException):
        pass

    class ChildError(ParentError):
        pass

    assert ChildError("Nested failure").to_dict()["type"] == "ChildError"
