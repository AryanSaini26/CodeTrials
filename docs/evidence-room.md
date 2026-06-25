# Enterprise evidence room

A single downloadable package that answers a security team's questions — useful
during a design-partner security review.

```bash
codetrials enterprise evidence-room --out evidence-room.zip
```

## Contents

| File | What it covers |
|---|---|
| `README.md` | Overview and how to reproduce the proofs |
| `security-package.md` | Data handling, threat model, redaction, sandbox limits |
| `security-questionnaire.md` | Vendor security questionnaire (Q&A) |
| `redaction-test.txt` | Proof that uploads/telemetry reject secrets |
| `data-flow.txt` | Where data goes (local-first by default) |
| `responsible-disclosure.md` | How to report security issues |

Everything is generated from the same modules the product uses, so the
redaction proof is reproducible with `codetrials security redaction-test`. The
package avoids overclaiming — it states limits plainly. See also
[`docs/security/`](security/).
