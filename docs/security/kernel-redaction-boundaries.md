# Kernel redaction boundaries

Everything the kernel emits for sharing is **public-safe**: categories, hashes, decisions,
reason codes, and coarse buckets only.

## What is never in a public artifact
- Raw source, diffs, or prompts.
- Secret values (only the class and a hash).
- Raw file paths (only a category and a SHA-256 hash).
- Raw network hosts or payloads (only a category and a hash).
- Raw command strings (only a category and a hash).
- Hidden test output, private paths, or logs.

## What is allowed
- `path_category`, `path_hash`.
- `destination_category`, `destination_hash`, `bytes_out_bucket`.
- `secret_class`, `source_hash`.
- `command category`, `command_hash`, exit code, wall time.
- Decisions and reason codes.

The compiled policy file legitimately *names* secret-path patterns (e.g. `.env`) as deny
rules — those are policy, not leaked data. The local-sim backend additionally labels its
artifacts as simulation, not hard isolation.
