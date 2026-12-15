"""Trusted base branch only: retrieve exact PR diff through GitHub API, post head status."""

import json
import os
import pathlib
import re
import subprocess

from check_pr import classify
from review_diff import review
from risk_approval import semantic_triage


def gh(*args):
    return subprocess.check_output(["gh", *args], text=True, timeout=120)


HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def verify_patch(item):
    """Verify hunk lengths and GitHub addition/deletion totals, fail closed."""
    patch = item.get("patch")
    if not isinstance(patch, str) or not patch.strip():
        raise ValueError("Missing file patch; independent review incomplete")
    old_left = new_left = None
    additions = deletions = 0
    for line in patch.splitlines():
        match = HUNK.match(line)
        if match:
            if old_left is not None and (old_left != 0 or new_left != 0):
                raise ValueError("Truncated patch hunk")
            old_left = int(match.group(2) or 1)
            new_left = int(match.group(4) or 1)
        elif line == "\\ No newline at end of file":
            continue
        elif old_left is None or not line:
            raise ValueError("Unexpected patch line")
        elif line[0] == "+":
            additions += 1
            new_left -= 1
        elif line[0] == "-":
            deletions += 1
            old_left -= 1
        elif line[0] == " ":
            old_left -= 1
            new_left -= 1
        else:
            raise ValueError("Unexpected patch line")
        if old_left is not None and (old_left < 0 or new_left < 0):
            raise ValueError("Patch hunk exceeds declared length")
    if old_left != 0 or new_left != 0:
        raise ValueError("Incomplete patch hunk")
    if additions != item.get("additions") or deletions != item.get("deletions"):
        raise ValueError("Patch totals do not match GitHub metadata")


def complete_review_input(files, expected_count):
    if len(files) != expected_count or not files:
        raise ValueError("Incomplete changed-file list")
    seen = set()
    payload = []
    for item in files:
        filename = item["filename"]
        if filename in seen or not isinstance(filename, str) or not filename:
            raise ValueError("Duplicate or invalid changed path")
        seen.add(filename)
        previous = item.get("previous_filename")
        if item.get("status") == "renamed" and not previous:
            raise ValueError("Missing previous filename")
        verify_patch(item)
        payload.append(
            {
                "file": filename,
                "previous_file": previous,
                "status": item.get("status"),
                "patch": item["patch"],
            }
        )
    result = json.dumps(payload, ensure_ascii=False)
    if len(result.encode()) > 100000:
        raise ValueError("Oversized diff; split the pull request")
    return result


def main():
    event = json.loads(pathlib.Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    pr = event["pull_request"]
    repo = os.environ["GITHUB_REPOSITORY"]
    number = pr["number"]
    head = pr["head"]["sha"]
    base = pr["base"]["sha"]
    if (
        not re.fullmatch(
            "[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
            repo,
        )
        or type(number) is not int
        or (
            not all(
                (
                    re.fullmatch(
                        "[0-9a-f]{40}",
                        s,
                    )
                    for s in (head, base)
                )
            )
        )
    ):
        raise ValueError("Invalid PR event")
    url = f"{os.environ['GITHUB_SERVER_URL']}/{repo}/actions/runs/{os.environ['GITHUB_RUN_ID']}"

    def status(state, description):
        gh(
            "api",
            "--method",
            "POST",
            f"repos/{repo}/statuses/{head}",
            "-f",
            f"state={state}",
            "-f",
            "context=independent-ai-review",
            "-f",
            f"description={description}",
            "-f",
            f"target_url={url}",
        )

    status("pending", "Independent review in progress")
    try:
        current = json.loads(gh("api", f"repos/{repo}/pulls/{number}"))
        if current["head"]["sha"] != head or current["base"]["sha"] != base:
            raise RuntimeError("PR changed since event")
        # GitHub diff API may truncate large diffs. Require all changed files and patches; binary changes need human review.
        files = json.loads(
            gh(
                "api",
                "--paginate",
                "--slurp",
                f"repos/{repo}/pulls/{number}/files?per_page=100",
            )
        )
        files = [f for page in files for f in page]
        if len(files) != current["changed_files"] or any(
            ("patch" not in f for f in files)
        ):
            raise RuntimeError("Incomplete diff, independent human review required")
        triage = semantic_triage(current.get("body"))
        reviewed_metadata = (current.get("body"), current.get("labels"))
        if (
            triage != "high-risk"
            and classify(
                [
                    p
                    for f in files
                    for p in (
                        f["filename"],
                        f.get("previous_filename"),
                    )
                    if p
                ]
            )
            == "trivial"
            and "high-risk"
            not in {
                x["name"]
                for x in current.get(
                    "labels",
                    [],
                )
            }
        ):
            pathlib.Path(".evidence").mkdir(exist_ok=True)
            pathlib.Path(".evidence/independent-review.json").write_text(
                json.dumps(
                    {
                        "head": head,
                        "review_required": False,
                        "risk": "trivial",
                        "reason": "Documentation-only change; human approval and CI remain required",
                    }
                )
                + "\n"
            )
            status("success", "Trivial documentation change; AI review not required")
            return 0
        diff = complete_review_input(files, current["changed_files"])
        ok = review(diff, head, pathlib.Path(".evidence/independent-review.json"))
        current = json.loads(gh("api", f"repos/{repo}/pulls/{number}"))
        if (
            current["head"]["sha"] != head
            or current["base"]["sha"] != base
            or (current.get("body"), current.get("labels")) != reviewed_metadata
        ):
            raise RuntimeError("PR changed during review")
        status(
            "success" if ok else "failure",
            "Review completed" if ok else "Blocking findings or insufficient coverage",
        )
        return 0 if ok else 1
    except Exception:
        status("failure", "Review failed or incomplete; inspect trusted workflow")
        raise


if __name__ == "__main__":
    raise SystemExit(main())
