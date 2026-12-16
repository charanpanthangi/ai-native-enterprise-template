"""Check traceability for material pull requests. Human approvals remain GitHub-enforced."""

import argparse
import json
import os
import pathlib
import re
import subprocess

from risk_policy import classify
from risk_approval import semantic_triage

R = pathlib.Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=R, text=True).strip()


def check(event):
    pr = event["pull_request"]
    base = pr["base"]["sha"]
    head = pr["head"]["sha"]
    if not all((re.fullmatch("[0-9a-f]{40}", s) for s in (base, head))):
        raise ValueError("Invalid commit metadata")
    paths = (
        subprocess.check_output(
            [
                "git",
                "diff",
                "--no-renames",
                "--name-only",
                "-z",
                f"{base}...{head}",
                "--",
            ],
            cwd=R,
            text=True,
        )
        .rstrip("\x00")
        .split("\x00")
    )
    material = [p for p in paths if p and not p.startswith("docs/iterations/")]
    if not material:
        raise ValueError("PR has no material change")
    risk = classify(material)
    if "high-risk" in {label["name"] for label in pr.get("labels", [])}:
        risk = "high-risk"
    body = pr.get("body") or ""
    if semantic_triage(body) == "high-risk":
        risk = "high-risk"
    if not re.match(
        "^(feat|fix|docs|style|refactor|perf|test|build|ci|chore|revert)(\\([^)]+\\))?!?: .+",
        pr.get("title", ""),
    ):
        raise ValueError("Use a Conventional Commit PR title")
    if risk != "trivial":
        ids = set(re.findall("\\bREQ-[A-Za-z0-9-]+\\b", body))
        if not ids:
            raise ValueError("PR must cite a requirement identifier (REQ-...)")
        requirements = git("show", f"{head}:docs/REQUIREMENTS.md")
        if not ids <= set(re.findall("\\bREQ-[A-Za-z0-9-]+\\b", requirements)):
            raise ValueError("PR requirement ID missing from requirements register")
        candidates = [
            p
            for p in paths
            if re.fullmatch(
                "docs/iterations/[a-z0-9-]+\\.json",
                p,
            )
        ]
        if not candidates:
            raise ValueError("Material PR must add a sanitized iteration record")
        # Inspect exact head commit, not potentially modified worktree.
        if not any(
            (
                json.loads(
                    git(
                        "show",
                        f"{head}:{p}",
                    )
                ).get("kind")
                == "manual"
                for p in candidates
            )
        ):
            raise ValueError(
                "Automatic hook alone is insufficient: record sanitized task summary"
            )
    print(
        "Risk:",
        risk,
        "PR:",
        pr["number"],
        "Head:",
        head,
        "Changed paths:",
        len(material),
    )
    return {
        "risk": risk,
        "pr": pr["number"],
        "head": head,
        "base": base,
        "changed_paths": len(material),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--event", default=os.getenv("GITHUB_EVENT_PATH"))
    a = p.parse_args()
    if not a.event:
        p.error("GitHub PR event JSON is required")
    result = check(json.loads(pathlib.Path(a.event).read_text()))
    out = R / ".evidence"
    out.mkdir(exist_ok=True)
    (out / "pr-metadata.json").write_text(json.dumps(result, indent=2) + "\n")
