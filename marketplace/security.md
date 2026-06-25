# Security

CodeTrials evaluates untrusted agent output and treats diffs/threads as data,
never instructions. The hardened Docker sandbox provides isolation (not a perfect
boundary). Secrets are scanned and redacted; uploads reject secrets and forbidden
fields. Export the full package with `codetrials security package` or the
enterprise evidence room with `codetrials enterprise evidence-room`.
