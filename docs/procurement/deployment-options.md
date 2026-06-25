# Deployment options

| Mode | Where data lives | Best for |
| --- | --- | --- |
| Local CLI | Your machine | Trials, individual developers |
| Self-hosted | Your infrastructure | Teams with data-residency needs |
| Hosted beta | CodeTrials backend (redacted summaries only) | Convenience |

Self-hosted and local modes never transmit source code, diffs, or logs.
Retention and deletion are configurable (`codetrials retention`, `codetrials
data delete-report`).
