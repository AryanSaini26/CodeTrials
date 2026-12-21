"""Rank the public-example shortlist with the original model, before scoring."""
import hashlib
import json
import sys
from pathlib import Path

import torch
from repair import MODEL, load_model


@torch.inference_mode()
def likelihood(model, tokenizer, source, line):
    """Mean conditional probability in log space for the proposed statement."""
    parts = source.splitlines()
    prompt = "\n".join(parts[:line-1]) + "\n"
    prefix = tokenizer.encode(prompt, add_special_tokens=False)[-840:]
    answer = tokenizer.encode(parts[line-1] + "\n", add_special_tokens=False)[:128]
    ids = torch.tensor([prefix + answer])
    logits = model(ids).logits[0, len(prefix)-1:-1].log_softmax(dim=-1)
    return float(logits[torch.arange(len(answer)), answer].mean())


def main():
    _, model, tokenizer, revision = load_model()
    rows = [json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]
    assert len(rows) == 164
    for row in rows:
        choices = row["choices"]
        row["first"] = row["model"] = 0 if choices else None
        if len(choices) > 1:
            scores = [likelihood(model, tokenizer, x["code"], x["line"]) for x in choices]
            row["model"] = max(range(len(scores)), key=scores.__getitem__)
            row["scores"] = scores
    data = json.dumps(rows).encode()
    Path("frozen.json").write_bytes(data)
    print("FROZEN", MODEL, revision, hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
