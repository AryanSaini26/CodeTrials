"""Post-selection differential checks for the three known development behaviors."""
import json
from pathlib import Path

from development import isolated

PREAMBLE = """
import itertools, json
import more_itertools as api
class Callback:
    def __init__(self, kind, transform):
        self.kind = kind
        self.transform = transform
        self.calls = []
    def __bool__(self):
        if self.kind == 2:
            raise ValueError("cannot check truth")
        return self.kind == 1
    def __call__(self, v):
        self.calls.append(v)
        return self.transform(v)

def inputs():
    for size in range(5):
        yield from itertools.product(range(3), repeat=size)
out = []
"""

KEY = PREAMBLE + """
for seq, kind, mod, unhashable in itertools.product(inputs(), range(4), (1,2,3), (False, True)):
    cb = Callback(kind, lambda x: [x % mod] if unhashable else x % mod)
    try:
        result = api.all_unique(iter(seq), key=None if kind == 3 else cb)
    except Exception as exc:
        result = type(exc).__name__
    out.append([result,cb.calls])
print(json.dumps(out))
"""

VALIDATOR = PREAMBLE + """
for seq, kind, allowed in itertools.product(inputs(), range(4), range(8)):
    cb = Callback(kind, lambda k: bool(allowed & (1 << k)))
    try:
        buckets = api.bucket(iter(seq), key=lambda x:x, validator=None if kind == 3 else cb)
        result = [list(buckets[k]) for k in (1,0,2,1)]
    except Exception as exc:
        result = type(exc).__name__
    out.append([result,cb.calls])
print(json.dumps(out))
"""

DURATION = """
import datetime, humanize, json
print(json.dumps([humanize.naturaldelta(datetime.timedelta(days=d), months=flag)
                  for d in range(3651) for flag in (False, True)]))
"""
PROBES = {"m24": (KEY, 2904), "m31": (VALIDATOR, 3872), "p10": (DURATION, 7302)}


def sweep(root, key):
    code, size = PROBES[key]
    result = isolated(root, "-c", code)
    if result.returncode:
        raise RuntimeError(result.stderr[-500:])
    values = json.loads(result.stdout)
    assert len(values) == size
    return values


def compare(key, values):
    reference = values["reference"]
    buggy, candidate = (
        [i for i, (a, b) in enumerate(zip(reference, values[method], strict=True)) if a != b]
        for method in ("parent", "candidate")
    )
    assert buggy, "The differential check must detect the known defect"
    result = dict(count=len(reference), parent_misses=len(buggy), candidate_misses=len(candidate))
    if candidate:
        i = candidate[0]
        result.update(index=i, expected=reference[i], actual=values["candidate"][i])
        if key == "p10":
            result.update(days=i // 2, months=bool(i % 2))
    return result


if __name__ == "__main__":
    import tempfile

    from check_upstream import target

    seen = set()
    for name in ("completion", "larger"):
        rows = json.loads(Path(__file__).with_name(name + "-results.json").read_text())["rows"]
        for row in rows:
            if not row.get("strict") or row["sha"] in seen:
                continue
            seen.add(row["sha"])
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                root.chmod(0o755)
                result = target(root, row["case"], row, tests=False)
                print("AUDIT", json.dumps(result), flush=True)
