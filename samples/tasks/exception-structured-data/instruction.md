# Expose ClickException as structured data

Implement this feature in Click while preserving current behavior unless the criteria below specify otherwise.

## Acceptance criteria
- A base ClickException returns its concrete type name, message, and exit code.
- A subclass uses its overridden format_message() and exit_code in the mapping.
- The mapping can be serialized with json.dumps.
- Calling to_dict does not mutate the exception or alter show() output.

Add focused tests for the requested behavior and relevant edge cases.
