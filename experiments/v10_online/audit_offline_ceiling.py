"""Audit the restricted offline completion ceiling on V0.9's actual seed.

Run from the repository root:
    python experiments/v10_online/audit_offline_ceiling.py
The output is JSONL. This uses full order knowledge only for the offline
diagnostic and does not alter any online policy or its frozen results.
"""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from diagnose08 import diagnose
from online import H, W, D, candidates, limit, verify
from pilot09 import orders


def main():
    with (ROOT / "pilot09.jsonl").open() as f:
        prior = {r["case"]: r for r in map(json.loads, f)}
    counts = Counter()
    for i, items in orders():
        tag, path = diagnose(items)
        if tag == "witness":
            assert len(path) == len(items)
            verify(path, items)
            for k, p in enumerate(path):
                assert any(q == p for q, _ in candidates(path[:k], items[k]))
                limit(path[:k+1], 0, 8)
        elif tag == "volume":
            assert sum(a*b*h for a,b,h,m in items) > W*D*H
        if max(prior[i]["counts"]) == len(items):
            assert tag == "witness"
        counts[tag] += 1
        print(json.dumps({"case": i, "status": tag, "path": path}))
    assert sum(counts.values()) == len(prior) == 96
    print(dict(counts), file=sys.stderr)


if __name__ == "__main__":
    main()
