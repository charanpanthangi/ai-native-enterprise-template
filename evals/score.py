import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("expected")
p.add_argument("actual")
a = p.parse_args()
e = set(json.loads(Path(a.expected).read_text())["expected"])
f = set(json.loads(Path(a.actual).read_text())["findings"])
tp = len(e & f)
precision = tp / len(f) if f else 0
recall = tp / len(e) if e else 1
print(
    json.dumps(
        {
            "precision": precision,
            "recall": recall,
            "missed": sorted(e - f),
            "false_positives": sorted(f - e),
        }
    )
)
raise SystemExit(0 if f == e else 1)
