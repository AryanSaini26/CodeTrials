"""Single decode with fixed examples. Never include test code, case IDs or known fixes."""
import re

import torch
from structured import encode

EXAMPLES = """Bug: Keep a supplied callback even if bool(callback) is False.
Before: data = callback(data) if callback else data
After: data = callback(data) if callback is not None else data

Bug: Passing a false default argument should still override the fallback.
Before: logger = override or default_logger
After: logger = override if override is not None else default_logger

Bug: Convert millilitres to the nearest litre rather than flooring.
Before: litres = volume // 1000
After: litres = round(volume / 1000)

Bug: Equal dates count as on time.
Before: if sent < due:
After: if sent <= due:
"""

SYSTEM = ("Finish a one-line Python refactoring. Use the examples for style. "
          "Return only the changed line of Python. Preserve all identifiers.")


def context(question, window, line):
    old = dict(window)[line].strip()
    # Preserve only the existing tokens before the edit. The rest is generated.
    lead = ""
    match = re.match(r"([\w.]+\s*=(?!=)|if\b|return\b|elif\b|while\b)", old)
    if match:
        lead = match[0]
    if " if " in old and " else " in old:
        lead = old.split(" if ", 1)[0] + " if"
    body = EXAMPLES + f"\nBug: {question}\nBefore: {old}"
    return body, lead


@torch.inference_mode()
def complete(model, tokenizer, question, window, line, seed):
    body, lead = context(question, window, line)
    inp = encode(tokenizer, SYSTEM, body, "After:" + (" " + lead if lead else ""))
    torch.manual_seed(seed)
    ids = model.generate(
        **inp, max_new_tokens=48, temperature=0.35, do_sample=True,
        top_p=0.95, pad_token_id=tokenizer.eos_token_id,
        stop_strings=["\n"], tokenizer=tokenizer,
    )[0, inp.input_ids.shape[1]:]
    line_out = lead + tokenizer.decode(ids, skip_special_tokens=True).split("\n")[0]
    return line_out.strip(), int(inp.input_ids.shape[1]), len(ids)
