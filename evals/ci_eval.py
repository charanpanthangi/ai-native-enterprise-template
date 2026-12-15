"""Run trusted fixture corpus against candidate skill text; never execute PR code."""

import base64
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from risk_approval import gh, paginated  # noqa: E402


def main():
    out = ROOT / ".evidence/skill-eval.json"
    cmd = [sys.executable, str(ROOT / "evals/run_all.py"), "--live", "--out", str(out)]
    if os.environ["GITHUB_EVENT_NAME"] != "pull_request_target":
        return subprocess.run(cmd, cwd=ROOT).returncode
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    pr = event["pull_request"]
    repo = os.environ["GITHUB_REPOSITORY"]
    head = pr["head"]["sha"]
    endpoint = f"repos/{repo}/pulls/{pr['number']}"

    def status(state, description):
        gh(
            "api",
            "--method",
            "POST",
            f"repos/{repo}/statuses/{head}",
            "-f",
            f"state={state}",
            "-f",
            "context=skill-regression",
            "-f",
            f"description={description}",
        )

    status("pending", "Checking skill regression requirements")
    try:
        current = json.loads(gh("api", endpoint))
        if (
            current["head"]["sha"] != head
            or current["base"]["sha"] != pr["base"]["sha"]
        ):
            raise ValueError("PR changed")
        files = paginated(endpoint + "/files?per_page=100")
        if len(files) != current["changed_files"]:
            raise ValueError("Incomplete PR file list")
        changed = [
            p
            for f in files
            for p in [
                f["filename"],
                f.get("previous_filename", ""),
            ]
        ]
        relevant = any(
            (
                p.startswith(
                    (
                        ".agents/skills/",
                        "evals/",
                        ".engineering/skill-registry",
                        "scripts/review_diff.py",
                    )
                )
                for p in changed
            )
        )
        if not relevant:
            status("success", "No canonical skill or evaluation changes")
            return 0
        if os.getenv("AI_DATA_EGRESS_APPROVED") != "true":
            raise ValueError("External evaluation data egress not authorized")
        baseline = ROOT / ".evidence/skill-eval-baseline.json"
        baseline_cmd = [
            sys.executable,
            str(ROOT / "evals/run_all.py"),
            "--live",
            "--out",
            str(baseline),
        ]
        baseline_run = subprocess.run(baseline_cmd, cwd=ROOT)
        if not baseline.is_file():
            raise RuntimeError("Trusted-base live baseline was not recorded")
        if baseline_run.returncode != 0:
            print(
                "Trusted base failed its threshold; candidate must still satisfy the strict gate."
            )
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp)
            registry = json.loads(
                (ROOT / ".engineering/skill-registry.json").read_text()
            )["skills"]
            for skill in registry:
                folder = candidate / skill
                folder.mkdir()
                # GitHub can serve PR blobs from base repository by exact head SHA.
                # Limit candidate inputs to known skill names and tracked textual references.
                prefix = f".agents/skills/{skill}/"
                listing = [
                    p.relative_to(ROOT).as_posix()
                    for p in (ROOT / prefix).rglob("*")
                    if p.is_file() and p.suffix == ".md"
                ]
                listing.extend(
                    (
                        p
                        for p in changed
                        if p.startswith(prefix)
                        and p.endswith(".md")
                        and (p not in listing)
                    )
                )
                for path in sorted(set(listing)):
                    if any((x in ("", ".", "..") for x in path.split("/"))):
                        raise ValueError("Unsafe skill path")
                    data = json.loads(
                        gh(
                            "api",
                            f"repos/{repo}/contents/{path}?ref={head}",
                        )
                    )
                    if (
                        data.get("type") != "file"
                        or data.get("encoding") != "base64"
                        or data.get(
                            "size",
                            0,
                        )
                        > 50000
                    ):
                        raise ValueError("Unreviewable skill asset")
                    dest = candidate / Path(path).relative_to(".agents/skills")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(base64.b64decode(data["content"], validate=False))
            rc = subprocess.run(
                [*cmd, "--skills-dir", str(candidate)],
                cwd=ROOT,
            ).returncode
        current = json.loads(gh("api", endpoint))
        if (
            current["head"]["sha"] != head
            or current["base"]["sha"] != pr["base"]["sha"]
        ):
            raise ValueError("PR changed during evaluation")
        status(
            "success" if rc == 0 else "failure",
            "Live trusted-corpus regression completed"
            if rc == 0
            else "Live skill regression failed",
        )
        return rc
    except Exception:
        status("failure", "Skill regression missing or incomplete")
        raise


if __name__ == "__main__":
    raise SystemExit(main())
