"""Paired single-edit trial. Never execute proposed Python on the host."""

import ast
import base64
import json
import re
import shutil
import subprocess
import tempfile
import time
import zlib
from pathlib import Path

from codeatlas.agent_context import build_context_pack
from codeatlas.config import CodeAtlasConfig
from codeatlas.graph.store import GraphStore
from codeatlas.indexer import RepoIndexer

HERE = Path(__file__).parent
IMAGE = "python:3.12-slim"
MODEL = "Qwen/Qwen2.5-Coder-0.5B-Instruct"
SEEDS = (11, 29, 47)


def git(root, *args):
    return subprocess.check_output(
        ["git", *args], cwd=root, timeout=90, text=True, encoding="utf-8"
    )


def checkout(root, case):
    repo = case["repo"]
    if repo not in {"more-itertools/more-itertools", "python-humanize/humanize"}:
        raise ValueError(repo)
    checkout_dir = root / repo.split("/")[-1]
    if not checkout_dir.exists():
        git(root, "clone", "-q", f"https://github.com/{repo}.git", str(checkout_dir))
    if git(checkout_dir, "rev-parse", case["fix"] + "^").strip() != case["base"]:
        raise RuntimeError("Parent moved")
    git(checkout_dir, "checkout", "--detach", "-q", case["base"])
    return checkout_dir


def verify(source, module, content, check):
    """Use a clean, credential-free namespace package and disposable offline sandbox."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        root.chmod(0o755)
        target = root / module.parent.name
        target.mkdir()
        for path in (source / module.parent).glob("*.py"):
            if path.name != "__init__.py":
                shutil.copyfile(path, target / path.name)
        (target / "__init__.py").write_text("")
        (target / module.name).write_text(content)
        runner = f"import {target.name}.{module.stem} as x\n{check}"
        cmd = [
            "docker", "run", "--rm", "--network=none", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "--memory=192m", "--pids-limit=24",
            "--cpus=1", "--user=65534:65534", "--ulimit", "cpu=3:4",
            "--mount", f"type=bind,src={root},dst=/code,readonly", "-w", "/code",
            IMAGE, "python", "-B", "-c", runner,
        ]
        res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        if res.returncode in (125, 126, 127):
            raise RuntimeError("Docker unavailable")
        return res.returncode == 0


def plain_candidates(root, query):
    words = set(re.findall(r"[a-z_]\w+", query.lower()))
    results = []
    for path in sorted(root.rglob("*.py")):
        if any(part.startswith(".") for part in path.relative_to(root).parts):
            continue
        for i, line in enumerate(path.read_text(errors="replace").splitlines(), 1):
            overlap = words.intersection(re.findall(r"[a-z_]\w+", line.lower()))
            if overlap:
                results.append((sum(len(w) for w in overlap), str(path), i))
    return [(Path(p), i) for _, p, i in sorted(results, key=lambda x: -x[0])]


def locate(root, query, use_graph):
    if not use_graph:
        return plain_candidates(root, query)
    store = GraphStore()
    try:
        RepoIndexer(CodeAtlasConfig.find_and_load(root), store).index_full()
        pack = build_context_pack(
            store, query, mode="fts", expand_graph=True, budget_tokens=2000, limit=10
        )
        return [
            (Path(hit["symbol"]["file"]), hit["symbol"]["line"]) for hit in pack["results"]
        ]
    finally:
        store.close()


def excerpt(path, start):
    """Focus the fixed token budget on executable lines in the first retrieved block."""
    source = path.read_text()
    lines = source.splitlines()
    tree = ast.parse(source)
    scopes = [
        n for n in ast.walk(tree)
        if isinstance(n, (ast.FunctionDef, ast.ClassDef))
        and n.lineno <= start <= n.end_lineno
    ]
    low, high = max(1, start - 8), min(len(lines), start + 45)
    if scopes:
        node = min(scopes, key=lambda n: n.end_lineno - n.lineno)
        low, high = node.lineno, node.end_lineno
    strings = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant):
            strings.update(range(n.lineno, n.end_lineno + 1))
    return [
        (i, lines[i - 1]) for i in range(low, high + 1)
        if i not in strings and lines[i - 1].strip() and not lines[i - 1].lstrip().startswith("#")
    ][:55]


def propose(model, tokenizer, question, window):
    import torch

    source = "\n".join(f"{n}: {line}" for n, line in window)
    guide = (
        "Fix the Python bug by replacing one numbered line. Return only the line number, "
        "colon, then corrected Python. Keep indentation implicit. Example: 25: return a + b"
    )
    msg = [{"role": "system", "content": guide},
           {"role": "user", "content": question + "\n" + source}]
    prompt = tokenizer.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=1024)
    for seed in SEEDS:
        torch.manual_seed(seed)
        start = time.perf_counter()
        with torch.inference_mode():
            result = model.generate(
                **inputs, max_new_tokens=48, do_sample=True, temperature=0.35,
                top_p=0.95, pad_token_id=tokenizer.eos_token_id,
            )[0, inputs.input_ids.shape[1]:]
        elapsed = time.perf_counter() - start
        text = tokenizer.decode(result, skip_special_tokens=True)
        yield seed, text, len(inputs.input_ids[0]), len(result), round(elapsed, 3)


def apply_edit(text, window, answer):
    match = re.search(r"(?m)^\s*(\d+):[ \t]*(.+)$", answer)
    if not match:
        return None, None, "unparseable"
    n = int(match[1])
    if n not in dict(window):
        return None, None, "line_outside_context"
    lines = text.splitlines(keepends=True)
    original = lines[n - 1]
    indent = original[:len(original)-len(original.lstrip())]
    lines[n - 1] = indent + match[2].strip() + "\n"
    patch = "".join(lines)
    if patch == text:
        return None, None, "unchanged"
    try:
        ast.parse(patch)
    except (SyntaxError, ValueError):
        return None, None, "syntax"
    return n, patch, "valid"


def evaluate(key, case, root, model, tokenizer):
    source = checkout(root, case)
    package = Path(case["file"])
    old = (source / package).read_text()
    # Calibration and tests stay out of the model prompt.
    fixed = git(source, "show", case["fix"] + ":" + case["file"])
    for text, correct in ((old, False), (fixed, True)):
        assert verify(source, package, text, case["control"])
        assert verify(source, package, text, case["oracle"]) == correct
    for graph in (False, True):
        started = time.perf_counter()
        hits = locate(source, case["prompt"], graph)
        lookup_ms = round((time.perf_counter()-started)*1000, 1)
        selected, line = hits[0] if hits else (None, 0)
        if selected and not selected.is_absolute():
            selected = source / selected
        rel = selected.relative_to(source).as_posix() if selected else ""
        window = excerpt(selected, line) if selected else []
        for seed, answer, tokens, generated, elapsed in propose(
            model, tokenizer, case["prompt"], window
        ):
            changed, patch, reason = (
                apply_edit(selected.read_text(), window, answer) if selected
                else (None, None, "no_hits")
            )
            allowed = rel == case["file"] and patch is not None
            control = verify(source, package, patch, case["control"]) if allowed else None
            passed = verify(source, package, patch, case["oracle"]) if allowed else False
            yield dict(
                case=key, method="stratum" if graph else "lexical", seed=seed,
                first_file=rel, first_line=line, located=rel == case["file"], edit=changed,
                edit_status=reason, right_file=rel == case["file"],
                status=("wrong_file" if rel != case["file"] else reason if not allowed
                        else "control_failed" if not control else "verified" if passed
                        else "regression_test_failed"),
                at_token_limit=generated == 48, allowed=allowed, regression=control is False,
                fixed=passed and bool(control),
                prompt_tokens=tokens, output_tokens=generated, generation_s=elapsed,
                cold_retrieval_ms=lookup_ms,
            )


def load_model():
    from huggingface_hub import hf_hub_download
    from transformers import AutoModelForCausalLM, AutoTokenizer

    cases = json.loads((HERE / "cases.json").read_text())
    revision = "ea3f2471cf1b1f0db85067f1ef93848e38e88c25"
    files = (
        "config.json", "generation_config.json", "tokenizer.json",
        "tokenizer_config.json", "model.safetensors",
    )
    for name in files:
        path = hf_hub_download(MODEL, name, revision=revision)
    snapshot = Path(path).parent
    tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True)
    model = AutoModelForCausalLM.from_pretrained(
        snapshot, use_safetensors=True, local_files_only=True, dtype="float32"
    ).eval()
    print("MODEL", MODEL, revision, flush=True)
    return cases, model, tokenizer, revision


def main():
    cases, model, tokenizer, revision = load_model()
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for k, case in cases.items():
            print("TRIAL", k, flush=True)
            for outcome in evaluate(k, case, Path(tmp), model, tokenizer):
                rows.append(outcome)
                print("OUTCOME", json.dumps(outcome), flush=True)
    assert len(rows) == 60
    data = json.dumps(dict(model=MODEL, revision=revision, rows=rows)).encode()
    Path("paired.json").write_bytes(data)
    print("PAIRED", base64.b64encode(zlib.compress(data)).decode())


if __name__ == "__main__":
    main()
