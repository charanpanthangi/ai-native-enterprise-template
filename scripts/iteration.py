"""Sanitized checkpoint metadata. No transcripts, raw session IDs or AI-written PASS."""

import argparse
import datetime
import hashlib
import json
import pathlib
import re
import subprocess
import uuid

R = pathlib.Path(__file__).resolve().parents[1]
D = R / "docs/iterations"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=R, text=True).strip()


def head():
    try:
        return git("rev-parse", "HEAD")
    except subprocess.CalledProcessError:
        return None


def record(
    task,
    summary,
    next_step="",
    pr=None,
    session="",
    kind="manual",
    snapshot=None,
):
    if (
        not task.strip()
        or not summary.strip()
        or len(task) > 200
        or (len(summary) > 2000)
        or (len(next_step) > 1000)
    ):
        raise ValueError("Checkpoint fields must be nonempty, sanitized and bounded")
    now = datetime.datetime.now(datetime.timezone.utc)
    slug = re.sub("[^a-z0-9]+", "-", task.lower()).strip("-")[:40] or "task"
    id = f"{now:%Y%m%d}-{slug}-{uuid.uuid4().hex[:12]}"
    data = {
        "id": id,
        "date": now.isoformat(),
        "task": task,
        "summary": summary,
        "next": next_step,
        "pr": pr,
        "session_hash": hashlib.sha256(session.encode()).hexdigest()
        if session
        else None,
        "base_commit": head(),
        "kind": kind,
        "snapshot": snapshot,
    }
    D.mkdir(parents=True, exist_ok=True)
    f = D / (id + ".json")
    with f.open("x") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")
    return f


def records():
    return [json.loads(f.read_text()) for f in sorted(D.glob("*.json"))]


def dashboard():
    rows = records()
    print("# Iteration dashboard (generated from recorded checkpoints and Git)")
    print("Recorded checkpoints:", len(rows))
    print("Distinct linked PRs:", len({a["pr"] for a in rows if a.get("pr")}))
    print(
        "Distinct hashed sessions:",
        len({a["session_hash"] for a in rows if a.get("session_hash")}),
    )
    print("Git commits:", git("rev-list", "--count", "HEAD") if head() else 0)
    print(
        "Counts are observed lower bounds, not productivity metrics. CI evidence remains in CI artifacts."
    )
    for a in rows:
        print(a["id"], a["task"], a["summary"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("record")
    a.add_argument("--task", required=True)
    a.add_argument("--summary", required=True)
    a.add_argument("--next", default="")
    a.add_argument("--pr", type=int)
    a.add_argument("--session", default="")
    sub.add_parser("dashboard")
    x = p.parse_args()
    if x.cmd == "record":
        print(record(x.task, x.summary, x.next, x.pr, x.session))
    else:
        dashboard()
