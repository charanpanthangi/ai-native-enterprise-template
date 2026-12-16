"""Lifecycle adapter: records only changed source digest and anonymous session hash."""

import hashlib
import json
import os
import subprocess
import sys

from iteration import R, record, records, head


def checkpoint(payload):
    session = payload.get("session_id")
    if not isinstance(session, str) or not session or len(session) > 512:
        raise ValueError("Missing or invalid hook session ID")
    if payload.get("stop_hook_active"):
        return None
    # Do not read transcript_path or assistant messages, even if supplied.
    # Record committed or working-tree changes since the last observed SessionStart.
    raw = subprocess.check_output(
        [
            "git",
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
            "--",
            ".",
            ":(exclude)docs/iterations",
        ],
        cwd=R,
    )
    h = hashlib.sha256(raw + (head() or "").encode())
    for path in sorted(
        set(
            subprocess.check_output(
                ["git", "ls-files", "-co", "--exclude-standard", "-z"],
                cwd=R,
            ).split(b"\x00")
        )
    ):
        if not path or path.startswith(b"docs/iterations/"):
            continue
        f = R / os.fsdecode(path)
        h.update(path + b"\x00")
        if f.is_symlink():
            h.update(os.fsencode(os.readlink(f)))
        elif f.is_file():
            h.update(hashlib.sha256(f.read_bytes()).digest())
    snapshot = h.hexdigest()
    session_hash = hashlib.sha256(session.encode()).hexdigest()
    state = R / ".evidence/session-state"
    state.mkdir(parents=True, exist_ok=True)
    baseline = state / session_hash
    if payload.get("hook_event_name") == "SessionStart":
        baseline.write_text(snapshot)
        return None
    if baseline.is_file() and baseline.read_text() == snapshot:
        return None
    if not baseline.is_file() and (not raw):
        return None
    if any(
        (
            x.get("snapshot") == snapshot and x.get("session_hash") == session_hash
            for x in records()
        )
    ):
        return None
    return record(
        "agent-checkpoint",
        "Source snapshot changed; record sanitized task details before PR.",
        session=session,
        kind="hook",
        snapshot=snapshot,
    )


if __name__ == "__main__":
    try:
        checkpoint(json.load(sys.stdin))
        print("{}")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(
            "Checkpoint unavailable; record a sanitized checkpoint manually.",
            file=sys.stderr,
        )
        raise SystemExit(1) from exc
