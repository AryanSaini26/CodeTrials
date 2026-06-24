# Redaction

Secrets are scanned and redacted in diffs, logs, traces, prompts, and reports. Telemetry and cloud uploads enforce a field allowlist and refuse to send any payload containing a detected secret or a forbidden key (code, diff, prompt, logs, secrets, paths).
