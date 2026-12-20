"""Check position bias by scoring every candidate once in every position."""
import hashlib
import json
import tempfile
from pathlib import Path

import torch
from edits import apply, candidates
from repair import MODEL, checkout, excerpt, git, load_model, locate, verify
from structured import encode


@torch.inference_mode()
def rotate(model, tokenizer, question, edits):
    # Each column is a candidate. Each row rotates the order by one place.
    # Compare mean logits only within one question and set of candidates.
    n = len(edits)
    ids = [tokenizer.encode(str(i + 1), add_special_tokens=False) for i in range(n)]
    assert all(len(t) == 1 for t in ids)
    guide = "Choose one numbered Python change to fix the reported bug. Answer with its digit."
    scores, winners, tokens = [], [], []
    for offset in range(n):
        choices = edits[offset:] + edits[:offset]
        options = "\n".join(
            f"{i}. Change {e.before.strip()} to {e.after.strip()}"
            for i, e in enumerate(choices, 1)
        )
        inputs = encode(tokenizer, guide, question + "\n" + options, "Answer: ")
        logits = model(**inputs).logits[0, -1, [t[0] for t in ids]].float()
        scores.append(logits.roll(offset))
        winners.append(int(logits.argmax()))
        tokens.append(inputs.input_ids.shape[1])
    means = torch.stack(scores).mean(dim=0)
    if (means == means.max()).sum().item() != 1:
        return None, winners, tokens, means.tolist()
    return int(means.argmax()), winners, tokens, means.tolist()


def experiment(key, case, root, model, tokenizer):
    source = checkout(root, case)
    module = Path(case["file"])
    reference = git(source, "show", case["fix"] + ":" + case["file"])
    for src, expected in (((source/module).read_text(), False), (reference, True)):
        assert verify(source, module, src, case["control"])
        assert verify(source, module, src, case["oracle"]) == expected
    for graph in (False, True):
        question = case["prompt"]
        path, first = locate(source, question, graph)[0]
        path = source / path
        text = path.read_text()
        window = excerpt(path, first)
        items = candidates(text, window, question)
        idx, winners, tokens, scores = None, [], [], []
        patch = control = passed = None
        status = "no_candidates"
        if items:
            idx, winners, tokens, scores = rotate(model, tokenizer, question, items)
            status = "tie"
        if idx is not None:
            try:
                patch = apply(text, window, items[idx])
            except (ValueError, SyntaxError):
                status = "syntax"
        if path.relative_to(source) != module:
            status = "wrong_file"
        elif patch is not None:
            control = verify(source, module, patch, case["control"])
            passed = verify(source, module, patch, case["oracle"])
            status = ("control_failed" if not control else "verified" if passed
                      else "regression_test_failed")
        yield dict(case=key, method="stratum" if graph else "lexical",
                   candidates=len(items), winning_positions=winners, input_tokens=tokens,
                   means=scores, index=idx, control=control, oracle=passed, status=status,
                   patch_id=hashlib.sha256(patch.encode()).hexdigest() if patch else None)


def main():
    cases, model, tokenizer, revision = load_model()
    with tempfile.TemporaryDirectory() as tmp:
        rows = [r for k, case in cases.items()
                for r in experiment(k, case, Path(tmp), model, tokenizer)]
    assert len(rows) == 20
    data = json.dumps(dict(model=MODEL, revision=revision, rows=rows))
    print("ROTATED", data)
    Path("rotated.json").write_text(data + "\n")


if __name__ == "__main__":
    main()
