"""Deterministic, fail-closed gate runner. Local evidence is not an attestation."""

import argparse
import datetime
import hashlib
import json
import os
import pathlib
import signal
import stat
import subprocess
import time
import uuid

from risk_policy import require_project_inventory, read_inventory

ROOT = pathlib.Path(__file__).resolve().parents[1]
GATES = ("lint", "format", "typecheck", "test", "coverage", "build", "security", "docs")
PROFILES = ("python", "javascript", "typescript", "java", "go")


def load(p):
    return json.loads((ROOT / p).read_text())


def fingerprint():
    h = hashlib.sha256()
    paths = subprocess.check_output(
        ["git", "ls-files", "-co", "--exclude-standard", "-z"],
        cwd=ROOT,
    ).split(b"\x00")
    for raw in sorted(set(paths)):
        if not raw:
            continue
        p = ROOT / os.fsdecode(raw)
        h.update(raw + b"\x00")
        if p.is_symlink():
            h.update(b"link\x00" + os.fsencode(os.readlink(p)))
        elif p.is_file():
            h.update(
                str(stat.S_IMODE(p.stat().st_mode)).encode()
                + b"\x00"
                + hashlib.sha256(p.read_bytes()).digest()
            )
        elif p.exists():
            raise ValueError(f"Unsupported source path: {p}")
        else:
            h.update(b"deleted")
    return h.hexdigest()


def run(cmd, timeout):
    start = time.monotonic()
    try:
        process = subprocess.Popen(cmd, cwd=ROOT, start_new_session=True)
        try:
            code = process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            code = 124
    except FileNotFoundError:
        code = 127
    except OSError:
        code = 126
    return {
        "command": cmd,
        "exit_code": code,
        "seconds": round(time.monotonic() - start, 3),
        "status": "passed" if code == 0 else "failed",
    }


def valid_commands(cmds):
    return (
        isinstance(
            cmds,
            list,
        )
        and bool(cmds)
        and all(
            (
                isinstance(
                    cmd,
                    list,
                )
                and bool(cmd)
                and all(
                    (
                        isinstance(
                            x,
                            str,
                        )
                        and bool(x)
                        for x in cmd
                    )
                )
                for cmd in cmds
            )
        )
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gate", choices=[*GATES, "all", "core"])
    ap.add_argument(
        "--template-test", action="store_true", help="Synthetic starter acceptance only"
    )
    a = ap.parse_args()
    policy = load(".engineering/quality-policy.json")
    config = load(".engineering/project-profile.json")
    name = config["profile"]
    required = policy["required"]
    if required != list(GATES):
        ap.error("Required policy gates cannot be omitted or reordered")
    if name not in PROFILES:
        ap.error("Configure a supported project profile with scripts/bootstrap.py")
    marker = ROOT / ".engineering/starter-initialized"
    if not marker.is_file() or marker.read_text().strip() != name:
        ap.error("Starter not initialized; run setup or bootstrap first")
    if a.template_test and (
        a.gate != "all" or read_inventory(ROOT)["scope"] != "template-test"
    ):
        ap.error("--template-test requires all gates and a synthetic inventory")
    if a.gate == "all":
        try:
            require_project_inventory(ROOT, allow_fixture=a.template_test)
        except ValueError as exc:
            ap.error(str(exc))
    profile = load(f".engineering/profiles/{name}.json")
    profile.update(
        {
            "docs": [
                ["python3", "scripts/check_docs.py"],
                ["python3", "scripts/check_template.py"],
                ["python3", "scripts/check_config.py"],
            ],
            "security": [["python3", "scripts/security.py"]],
        }
    )
    # Control code must meet the same baseline for every application profile.
    if (ROOT / "ruff.toml").is_file():
        profile["lint"] = (
            profile["lint"]
            + [
                [
                    "python3",
                    "-m",
                    "ruff",
                    "check",
                    "--config",
                    "ruff.toml",
                    "scripts",
                    "evals",
                ]
            ]
            if "lint" in profile
            else []
        )
        profile["format"] = (
            profile["format"]
            + [
                [
                    "python3",
                    "-m",
                    "ruff",
                    "format",
                    "--check",
                    "--config",
                    "ruff.toml",
                    "scripts",
                    "evals",
                ]
            ]
            if "format" in profile
            else []
        )
    if a.gate == "all" and (ROOT / "scripts/lock_dependencies.py").is_file():
        profile["security"].insert(0, ["python3", "scripts/lock_dependencies.py"])
    before = fingerprint()
    results = {}
    selected = (
        required
        if a.gate == "all"
        else [g for g in required if g != "security"]
        if a.gate == "core"
        else [a.gate]
    )
    for gate in selected:
        commands = profile.get(gate)
        if not valid_commands(commands):
            results[gate] = [
                {
                    "status": "failed",
                    "reason": "invalid or missing commands",
                }
            ]
            continue
        results[gate] = [
            run(
                cmd,
                policy["command_timeout_seconds"],
            )
            for cmd in commands
        ]
    after = fingerprint()
    ok = before == after and all(
        (
            results[g] and all((x["status"] == "passed" for x in results[g]))
            for g in selected
        )
    )
    evidence = {
        "schema_version": 1,
        "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "profile": name,
        "scope": a.gate,
        "source_before": before,
        "source_after": after,
        "ci_run": os.getenv("GITHUB_RUN_ID"),
        "ci_commit": os.getenv("GITHUB_SHA"),
        "results": results,
        "passed": ok,
        "all_required_gates_passed": ok and a.gate == "all" and not a.template_test,
        "synthetic_template_test": a.template_test,
    }
    out = ROOT / ".evidence"
    if out.is_symlink():
        raise SystemExit("Evidence directory must not be a symlink")
    out.mkdir(exist_ok=True)
    p = out / f"validation-{uuid.uuid4()}.json"
    with p.open("x") as f:
        json.dump(evidence, f, indent=2)
    print(f"Evidence: {p}; passed={ok}; scope={a.gate}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
