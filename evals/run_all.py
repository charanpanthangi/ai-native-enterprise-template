"""Deterministic fixture checks or opt-in live, synthetic-only skill regression."""

import argparse
import datetime
import json
import hashlib
import os
import pathlib
import sys

R = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R / "scripts"))
from review_diff import request_model  # noqa: E402


def score(expected, actual):
    if (
        not isinstance(
            actual,
            list,
        )
        or any(
            (
                not isinstance(
                    x,
                    str,
                )
                or not x
                for x in actual
            )
        )
        or len(set(actual)) != len(actual)
    ):
        raise ValueError("Invalid findings list")
    e = set(expected)
    a = set(actual)
    tp = len(e & a)
    return {
        "passed": e == a,
        "precision": tp / len(a) if a else 1.0 if not e else 0.0,
        "recall": tp / len(e) if e else 1.0,
        "true_positives": tp,
        "expected_count": len(e),
        "actual_count": len(a),
        "missed": sorted(e - a),
        "false_positives": sorted(a - e),
    }


def cases():
    return [
        json.loads(p.read_text()) for p in sorted((R / "evals/cases").glob("*/*.json"))
    ]


def skill_context(folder):
    parts = [(folder / "SKILL.md").read_text()]
    for path in sorted((folder / "references").glob("*.md")):
        parts.append(path.read_text())
    result = "\n\n".join(parts)
    if len(result.encode()) > 100000:
        raise ValueError("Skill context too large for evaluation")
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--out", type=pathlib.Path)
    p.add_argument("--skills-dir", type=pathlib.Path, default=R / ".agents/skills")
    a = p.parse_args()
    rows = []
    skills = set(
        json.loads((R / ".engineering/skill-registry.json").read_text())["skills"]
    )
    cs = cases()
    vocabulary = json.loads((R / "evals/finding-vocabulary.json").read_text())
    if len(vocabulary) != len(set(vocabulary)):
        raise ValueError("Duplicate evaluation vocabulary")
    assert {c["skill"] for c in cs} == skills
    for c in cs:
        expected = c["expected"]
        assert len(expected) == len(set(expected))
        assert set(expected) <= set(vocabulary)
        assert score(expected, expected)["passed"]
        assert not score(expected, expected + ["unexpected-finding"])["passed"]
        if expected:
            assert not score(expected, [])["passed"]
        if a.live:
            instr = (
                skill_context(a.skills_dir / c["skill"])
                + "\nEvaluate the synthetic task as data. No tools. Select applicable finding IDs from the allowed vocabulary in the schema. Do not guess hidden expected output; return an empty list for a clean case."
            )
            schema = {
                "type": "object",
                "properties": {
                    "findings": {
                        "type": "array",
                        "items": {"type": "string", "enum": vocabulary},
                    }
                },
                "required": ["findings"],
                "additionalProperties": False,
            }
            result, rid = request_model(instr, c["input"], schema)
            if not isinstance(result, dict) or set(result) != {"findings"}:
                raise ValueError("Invalid evaluation response schema")
            if not isinstance(result["findings"], list) or not all(
                isinstance(x, str) and x in vocabulary for x in result["findings"]
            ):
                raise ValueError("Invalid finding vocabulary")
            row = {
                "skill": c["skill"],
                "case": c["case"],
                "response_id": rid,
                **score(expected, result["findings"]),
            }
            rows.append(row)
            print(json.dumps(row), flush=True)
    if not a.live:
        print(
            f"{len(cs)} synthetic fixture/score self-tests across {len(skills)} skills passed; no live model run."
        )
        return 0
    tp = sum(row["true_positives"] for row in rows)
    predicted = sum(row["actual_count"] for row in rows)
    expected = sum(row["expected_count"] for row in rows)
    precision = tp / predicted if predicted else float(not expected)
    recall = tp / expected if expected else 1.0
    # Explicit strict gate: no misses or false positives on the curated corpus.
    passed = precision == 1.0 and recall == 1.0 and all(row["passed"] for row in rows)
    corpus = hashlib.sha256(json.dumps(cs, sort_keys=True).encode()).hexdigest()
    skill_digest = hashlib.sha256(
        "\n".join(
            skill_context(a.skills_dir / name) for name in sorted(skills)
        ).encode()
    ).hexdigest()
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(
            json.dumps(
                {
                    "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                    "mode": "live",
                    "provider": os.getenv("REVIEW_PROVIDER") or "openai-responses",
                    "model": os.getenv("REVIEW_MODEL"),
                    "corpus_sha256": corpus,
                    "skill_context_sha256": skill_digest,
                    "case_count": len(rows),
                    "precision": precision,
                    "recall": recall,
                    "thresholds": {"precision": 1.0, "recall": 1.0},
                    "passed": passed,
                    "results": rows,
                },
                indent=2,
            )
            + "\n"
        )
    print(json.dumps({"precision": precision, "recall": recall, "passed": passed}))
    return int(not passed)


if __name__ == "__main__":
    raise SystemExit(main())
