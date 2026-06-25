# Security overview

CodeTrials is the independent trust layer for AI coding agents. It evaluates
agent-generated changes without taking custody of your source code.

- Local-first: runs on your machine or your self-hosted infrastructure.
- Source code, raw diffs, logs, prompts, and secrets never leave your
  infrastructure by default.
- Only a redacted report summary is shared if you explicitly opt in to cloud
  upload.
- Secret redaction runs before anything is stored or shared; reproduce it with
  `codetrials security redaction-test`.

We do not claim any certification we do not hold.
