# Threat model

CodeTrials evaluates *untrusted* agent output. The diff and any repo/Slack text are treated as data, never as instructions. The sandbox provides process/network isolation but is not a perfect security boundary; run untrusted code under `--sandbox hardened-docker`.
