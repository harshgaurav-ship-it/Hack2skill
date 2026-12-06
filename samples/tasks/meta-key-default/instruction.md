# Pass a fallback for missing context metadata

Implement this feature in Click while preserving current behavior unless the criteria below specify otherwise.

## Acceptance criteria
- An existing metadata value is passed through unchanged.
- An existing value of None is not replaced by the fallback.
- A missing key uses the provided fallback, including an explicit None fallback.
- A missing key without a default still raises KeyError and the generated decorator docstring remains correct.

Add focused tests for the requested behavior and relevant edge cases.
