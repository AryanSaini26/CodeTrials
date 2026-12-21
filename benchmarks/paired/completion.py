"""Localize a one-line edit and compare generation with a rule-assisted selector.

No prompt builder accepts gold locations, tests, reference code or verdicts.
The ten issues are development examples. Keep all misses and model-only scores.
"""
import base64
import hashlib
import json
import os
import random
import re
import tempfile
import zlib
from pathlib import Path

import torch
from demonstrations import complete
from edits import apply, candidates, terms
from repair import MODEL, SEEDS, apply_edit, checkout, excerpt, git, load_model, locate, verify
from structured import encode

GUIDE = """You repair Python. Output one line of Python only. Preserve every local variable.
For optional arguments distinguish None from false values. For rounding use the numerical
operation requested. Do not change unrelated behavior. No explanations or markdown."""

EXAMPLES = """Issue: Raise the count by one, instead of decreasing it.
Old: count -= 1
New: count += 1
Issue: Values on the lower limit are valid.
Old: if price > floor:
New: if price >= floor:
"""


def prefix(original):
    """Lock only existing source bytes before a right hand side or predicate."""
    line = original.strip()
    if " if " in line and " else " in line:
        return line.split(" if ", 1)[0] + " if"
    match = re.match(r"([\w.]+\s*=(?!=)|if\b|elif\b|return\b|while\b)", line)
    return match[0] if match else ""


def focus(window, line):
    return "\n".join(s for n, s in window if abs(n - line) <= 4)


@torch.inference_mode()
def generate(model, tokenizer, question, window, line, seed):
    old = dict(window)[line].strip()
    lead = prefix(old)
    body = EXAMPLES + f"Context:\n{focus(window, line)}\nIssue: {question}\nOld: {old}"
    inp = encode(tokenizer, GUIDE, body, "New:" + (" " + lead if lead else ""))
    torch.manual_seed(seed)
    result = model.generate(
        **inp, max_new_tokens=48, temperature=0.35, do_sample=True,
        top_p=0.95, pad_token_id=tokenizer.eos_token_id, stop_strings=["\n"],
        tokenizer=tokenizer,
    )[0, inp.input_ids.shape[1]:]
    answer = lead + tokenizer.decode(result, skip_special_tokens=True).split("\n")[0]
    return answer.strip(), int(inp.input_ids.shape[1]), len(result)


def prior(question, edit):
    """Fixed semantic cues. They encode a hypothesis, not independent model performance."""
    words = terms(question)
    polarity = words & {"falsey", "falsy", "supplied", "provided", "callable", "false"}
    if polarity and edit.family in {"presence", "absence"}:
        return 1 if edit.family == "presence" else -1
    if words & {"nearest", "round", "rounding", "rounds"}:
        if edit.family == "rounding":
            return 1
        if edit.family == "truncate":
            return -1
    return 0


@torch.inference_mode()
def choose(model, tokenizer, question, items, seed):
    """Keep the original candidate set. Report the unaided choice and both ablations."""
    options = list(items)
    random.Random(seed).shuffle(options)
    text = "\n".join(
        f"{n}. Change {e.before.strip()} to {e.after.strip()}"
        for n, e in enumerate(options, 1)
    )
    guide = "Choose one numbered Python change to fix the reported bug. Answer with its digit."
    inp = encode(tokenizer, guide, question + "\n" + text, "Answer: ")
    ids = [tokenizer.encode(str(i + 1), add_special_tokens=False) for i in range(len(options))]
    assert all(len(t) == 1 for t in ids)
    logits = model(**inp).logits[0, -1, [t[0] for t in ids]]
    weights = torch.tensor([prior(question, e) for e in options], dtype=logits.dtype)
    return {
        "shuffled": options[int(logits.argmax())],
        "guided": options[int((logits + 2.0 * weights).argmax())],
        "prior_only": options[int(weights.argmax())],
    }


def proposals(model, tokenizer, query, src, graph):
    hits = locate(src, query, graph)
    if not hits:
        raise RuntimeError("Empty retrieval")
    path, anchor = hits[0]
    path = src / path
    window = excerpt(path, anchor)
    old = path.read_text()
    items = candidates(old, window, query)
    fallback = max(window, key=lambda row: len(terms(row[1]) & terms(query)))[0]
    line = items[0].line if items else fallback
    for seed in SEEDS:
        answer, n_in, n_out = generate(model, tokenizer, query, window, line, seed)
        n, patch, status = apply_edit(old, window, f"{line}: {answer}")
        yield path, "completion", seed, patch, status, n, n_in, n_out
        example, size, generated = complete(model, tokenizer, query, window, line, seed)
        n, patch, status = apply_edit(old, window, f"{line}: {example}")
        yield path, "few_shot", seed, patch, status, n, size, generated
        if not graph:
            continue
        opts = choose(model, tokenizer, query, items, seed) if items else {}
        for method in ("shuffled", "guided", "prior_only"):
            if method not in opts:
                yield path, method, seed, None, "no_candidates", None, 0, 0
                continue
            edit = opts[method]
            try:
                patch = apply(old, window, edit)
            except (SyntaxError, ValueError):
                patch = None
            yield path, method, seed, patch, "valid" if patch else "syntax", edit.line, 0, 0


def evaluate(key, case, src, model, tokenizer):
    root = checkout(src, case)
    frozen = []
    for graph in (False, True):
        for path, mode, seed, patch, status, n, ni, no in proposals(
            model, tokenizer, case["prompt"], root, graph
        ):
            row = dict(case=key, method="stratum" if graph else "lexical", mode=mode, seed=seed,
                       file=path.relative_to(root).as_posix(), line=n, status=status,
                       input_tokens=ni, output_tokens=no)
            frozen.append((row, patch))

    # First consult the known test and target after generating every candidate for this task.
    module = Path(case["file"])
    old = (root / module).read_text()
    fixed = git(root, "show", case["fix"] + ":" + case["file"])
    for contents, correct in ((old, False), (fixed, True)):
        assert verify(root, module, contents, case["control"])
        assert verify(root, module, contents, case["oracle"]) == correct
    verdicts = {}
    for row, patch in frozen:
        if row["file"] != case["file"]:
            row["status"] = "wrong_file"
        elif patch:
            h = hashlib.sha256(patch.encode()).hexdigest()
            row["sha"] = h
            row["replacement"] = patch.splitlines()[row["line"] - 1]
            if h not in verdicts:
                ok = verify(root, module, patch, case["control"])
                regression = verify(root, module, patch, case["oracle"])
                verdicts[h] = ("control_failed" if not ok else
                               "verified" if regression else "regression_test_failed")
            row["status"] = verdicts[h]
        yield row


def larger_model():
    """Resolve a checked model revision and load weights in the same CPU precision."""
    from huggingface_hub import HfApi, hf_hub_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    name = "Qwen/Qwen2.5-Coder-1.5B-Instruct"
    revision = HfApi().model_info(name).sha
    assert revision.startswith("2e1fd39")
    print("LARGER", name, revision, flush=True)
    for filename in ("config.json", "generation_config.json", "tokenizer.json",
                     "tokenizer_config.json", "model.safetensors"):
        path = hf_hub_download(name, filename, revision=revision)
    snapshot = Path(path).parent
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        snapshot, use_safetensors=True, local_files_only=True, dtype="float32"
    ).eval()
    cases = json.loads(Path(__file__).with_name("cases.json").read_text())
    return name, cases, model, tokenizer, revision


def main():
    if os.environ.get("REPAIR_SCALE") == "1.5B":
        name, cases, model, tokenizer, revision = larger_model()
    else:
        name = MODEL
        cases, model, tokenizer, revision = load_model()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for key, case in cases.items():
            for row in evaluate(key, case, Path(tmp), model, tokenizer):
                rows.append(row)
                print("OBS", json.dumps(row), flush=True)
    assert len(rows) == 210
    data = json.dumps(dict(model=name, revision=revision, rows=rows), indent=2).encode()
    Path("completion.json").write_bytes(data)
    print("COMPLETE", base64.b64encode(zlib.compress(data)).decode(), flush=True)


if __name__ == "__main__":
    main()
