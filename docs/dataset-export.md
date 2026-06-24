# Dataset export & publishing

Turn a CodeTrials suite into a portable benchmark dataset others can run —
without leaking the hidden tests it grades against.

```bash
codetrials dataset export suites/gold.yaml --out datasets/codetrials-gold
codetrials dataset validate datasets/codetrials-gold
```

## Layout

```
datasets/codetrials-gold/
  codetrials.dataset.yaml          # name, version, task list, CodeTrials version
  tasks/
    <task-id>/
      task.yaml                    # public fields + public tests
      prompt.md                    # the task prompt
      metadata.json                # tags, refs, public/hidden check counts
      hidden_tests_manifest.json   # hidden checks as SHA-256 hashes only
```

## Leak-safety

Public tests are exported in full. **Hidden tests are never written in the
clear** — only a SHA-256 of each hidden command, plus its name and expected
result. `dataset validate` confirms the structure *and* that no hidden check
exposes a raw command, so a published dataset can't leak the answers it grades.
