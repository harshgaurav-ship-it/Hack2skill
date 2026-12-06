# Expose TextWrapper truncation controls in public wrap_text

Implement this feature in Click while preserving current behavior unless the criteria below specify otherwise.

## Acceptance criteria
- Calls without max_lines preserve the current output exactly.
- A max_lines value of one returns one line with the configured placeholder when input needs truncation.
- When supplied, max_lines must be positive; zero or a negative value raises ValueError.
- Styled input is measured by visible width and the placeholder respects the requested width.
- When preserve_paragraphs is enabled, each paragraph is limited independently.

Add focused tests for the requested behavior and relevant edge cases.
