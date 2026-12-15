"""Resolve review events without trusting PR artifacts or executing PR files."""

import json
import os
import subprocess
import sys
from pathlib import Path

from risk_approval import gh, paginated


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    repo = os.environ["GITHUB_REPOSITORY"]
    kind = os.environ["GITHUB_EVENT_NAME"]
    default = event["repository"]["default_branch"]
    if kind == "pull_request_target":
        numbers = [event["pull_request"]["number"]]
    elif kind == "workflow_dispatch":
        numbers = [int(event["inputs"]["pr"])]
    elif kind == "workflow_run":
        run = event["workflow_run"]
        if run["event"] != "pull_request_review":
            raise ValueError("Unexpected signal event")
        # API association also handles fork signals with empty pull_requests metadata.
        candidates = paginated(
            f"repos/{repo}/commits/{run['head_sha']}/pulls?per_page=100"
        )
        numbers = [p["number"] for p in candidates if p["state"] == "open"]
        numbers += [p["number"] for p in run.get("pull_requests", [])]
        if not numbers:
            raise ValueError("Could not resolve PR; use trusted manual dispatch")
    else:
        raise ValueError("Unsupported event")
    failed = False
    for number in sorted(set(numbers)):
        pr = json.loads(gh("api", f"repos/{repo}/pulls/{number}"))
        if pr["state"] != "open" or pr["base"]["ref"] != default:
            continue
        result = subprocess.run(
            [
                sys.executable,
                "scripts/risk_approval.py",
                "--pr",
                str(number),
            ]
        )
        failed |= result.returncode != 0
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
