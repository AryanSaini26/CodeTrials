"""Compare line-focused generation and a constrained selector on the same pinned tasks."""
import base64
import hashlib
import json
import random
import tempfile
import time
import zlib
from pathlib import Path

import torch
from edits import apply, candidates, terms
from repair import (
    MODEL,
    SEEDS,
    apply_edit,
    checkout,
    excerpt,
    git,
    load_model,
    locate,
    verify,
)


def encode(tokenizer, guide, body, prefix):
    messages = [{"role": "system", "content": guide}, {"role": "user", "content": body}]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt + prefix, return_tensors="pt")
    if inputs.input_ids.shape[1] > 1024:
        raise ValueError("Input exceeds token budget")
    return inputs


@torch.inference_mode()
def select(model, tokenizer, question, items, seed):
    choices = list(items)
    random.Random(seed).shuffle(choices)
    options = "\n".join(
        f"{i}. Change {e.before.strip()} to {e.after.strip()}" for i, e in enumerate(choices, 1)
    )
    guide = "Choose one numbered Python change to fix the reported bug. Answer with its digit."
    while True:
        try:
            inputs = encode(tokenizer, guide, question + "\n" + options, "Answer: ")
            break
        except ValueError:
            if len(choices) == 1:
                raise
            choices.pop()
            options = options.rsplit("\n", 1)[0]
    ids = [tokenizer.encode(str(i), add_special_tokens=False) for i in range(1, len(choices)+1)]
    assert all(len(t) == 1 for t in ids)
    logits = model(**inputs).logits[0, -1, [t[0] for t in ids]]
    index = int(logits.argmax())
    return choices[index], inputs.input_ids.shape[1], len(choices), index


@torch.inference_mode()
def generate(model, tokenizer, question, window, line, seed):
    code = dict(window)
    guide = (
        "Correct the indicated buggy Python statement. Return ONLY its replacement line. "
        "Keep all variable names and the surrounding syntax. No markdown or explanation."
    )
    context = sorted(window, key=lambda item: abs(item[0]-line))[:26]
    while True:
        excerpt_text = "\n".join(s for _, s in sorted(context))
        body = f"{question}\nContext:\n{excerpt_text}\nBuggy line: {code[line].strip()}"
        try:
            inputs = encode(tokenizer, guide, body, "Corrected line: ")
            break
        except ValueError:
            if len(context) <= 1:
                raise
            context.pop()
    torch.manual_seed(seed)
    output = model.generate(
        **inputs, max_new_tokens=48, temperature=0.35, do_sample=True,
        top_p=0.95, pad_token_id=tokenizer.eos_token_id,
        stop_strings=["\n"], tokenizer=tokenizer,
    )[0, inputs.input_ids.shape[1]:]
    answer = tokenizer.decode(output, skip_special_tokens=True).strip()
    return answer, inputs.input_ids.shape[1], len(output)


def evaluate(key, case, root, model, tokenizer):
    source = checkout(root, case)
    module = Path(case["file"])
    reference = git(source, "show", case["fix"] + ":" + case["file"])
    for src, expected in (((source/module).read_text(), False), (reference, True)):
        assert verify(source, module, src, case["control"])
        assert verify(source, module, src, case["oracle"]) == expected
    question = case["prompt"]
    for graph in (False, True):
        start = time.perf_counter()
        hits = locate(source, question, graph)
        elapsed_ms = round((time.perf_counter()-start)*1000, 2)
        path, first = hits[0]
        path = source / path
        rel = path.relative_to(source).as_posix()
        text = path.read_text()
        window = excerpt(path, first)
        items = candidates(text, window, question)
        fallback = max(window, key=lambda row: len(terms(row[1]) & terms(question)))[0]
        line = items[0].line if items else fallback
        # Fixed, nonadaptive choices. No verdict is input to another proposal.
        for mode in ("rules", "selection", "generation"):
            for seed in ([0] if mode == "rules" else SEEDS):
                start = time.perf_counter()
                inputs, outputs, count, index = 0, 0, len(items), None
                family, patch, n, reason = None, None, None, "no_candidates"
                if mode == "generation":
                    answer, inputs, outputs = generate(
                        model, tokenizer, question, window, line, seed
                    )
                    n, patch, reason = apply_edit(text, window, f"{line}: {answer}")
                elif items:
                    if mode == "selection":
                        edit, inputs, count, index = select(model, tokenizer, question, items, seed)
                        outputs = 1
                    else:
                        edit = items[0]
                    n, family = edit.line, edit.family
                    try:
                        patch = apply(text, window, edit)
                        reason = "valid"
                    except (ValueError, SyntaxError):
                        reason = "syntax"
                elapsed = round(time.perf_counter()-start, 4)
                allowed = rel == case["file"] and patch is not None
                control = verify(source, module, patch, case["control"]) if allowed else None
                passed = verify(source, module, patch, case["oracle"]) if allowed else None
                if allowed and passed and control:
                    with Path("verified-lines.jsonl").open("a") as f:
                        record = [key, mode, seed, rel, n, patch.splitlines()[n-1]]
                        print(json.dumps(record), file=f)
                status = ("wrong_file" if rel != case["file"] else reason if not allowed
                          else "control_failed" if not control else "verified" if passed
                          else "regression_test_failed")
                yield dict(
                    case=key, method="stratum" if graph else "lexical", seed=seed,
                    mode=mode, first_file=rel, first_line=first, edit=n, family=family,
                    located=rel == case["file"], candidates=count, choice=index,
                    allowed=allowed, control=control, oracle=passed, status=status,
                    fixed=status == "verified", edit_status=reason, generation_s=elapsed,
                    prompt_tokens=inputs, output_tokens=outputs, cold_retrieval_ms=elapsed_ms,
                    patch_id=hashlib.sha256(patch.encode()).hexdigest() if patch else None,
                )


def main():
    cases, model, tokenizer, revision = load_model()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for k, case in cases.items():
            for outcome in evaluate(k, case, Path(tmp), model, tokenizer):
                rows.append(outcome)
                print("ROW", json.dumps(outcome), flush=True)
    assert len(rows) == 140
    data = json.dumps(dict(model=MODEL, revision=revision, rows=rows)).encode()
    Path("structured.json").write_bytes(data)
    print("STRUCTURED", base64.b64encode(zlib.compress(data)).decode())


if __name__ == "__main__":
    main()
