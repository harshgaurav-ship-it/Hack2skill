# Create parent directories when opening output files

Implement this feature in Click while preserving current behavior unless the criteria below specify otherwise.

## Acceptance criteria
- The default call still raises when a parent directory is missing.
- With create_parent_dirs enabled, write, append, and exclusive-create modes create missing parent directories.
- Read-only mode does not create directories.
- The '-' standard-stream behavior and atomic-write replacement behavior remain unchanged.

Add focused tests for the requested behavior and relevant edge cases.
