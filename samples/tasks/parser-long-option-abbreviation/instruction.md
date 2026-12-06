# Support opt-in unique long-option abbreviations

Implement this feature in Click while preserving current behavior unless the criteria below specify otherwise.

## Acceptance criteria
- The default parser still rejects abbreviations and accepts exact long options.
- With allow_abbrev enabled, a unique long-option prefix resolves to the registered option.
- An ambiguous prefix raises NoSuchOption and reports only matching options.
- Exact matches and explicit values take precedence and parse normally.

Add focused tests for the requested behavior and relevant edge cases.
