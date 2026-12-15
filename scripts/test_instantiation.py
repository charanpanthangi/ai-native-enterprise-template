"""Fresh projects: real local gates or full suite with network-enabled setup."""

import argparse
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

R = pathlib.Path(__file__).resolve().parents[1]
P = argparse.ArgumentParser()
P.add_argument("--full", action="store_true")
P.add_argument("--report", type=pathlib.Path)
A = P.parse_args()
profiles = ["python", "javascript", "typescript", "java", "go"]
local = {
    "python": ["test", "coverage", "docs"],
    "javascript": ["typecheck", "test", "coverage", "build", "docs"],
    "typescript": ["typecheck", "test", "coverage", "build", "docs"],
    "java": ["docs"],
    "go": ["lint", "format", "typecheck", "test", "coverage", "build", "docs"],
}
report = {}
with tempfile.TemporaryDirectory() as d:
    for profile in profiles:
        q = pathlib.Path(d) / profile
        shutil.copytree(
            R,
            q,
            ignore=shutil.ignore_patterns(
                ".git",
                ".evidence",
                ".tools",
                ".venv",
                "__pycache__",
            ),
        )

        def run(*args, check=True):
            return subprocess.run(args, cwd=q, check=check, timeout=1800)

        run("git", "init", "-q")
        run(
            sys.executable,
            "scripts/bootstrap.py",
            profile,
            "--name",
            "acceptance-test",
            "--containerized",
        )
        if A.full:
            run("./scripts/setup")
            run(
                sys.executable,
                "scripts/configure_risk.py",
                "--template-test",
                "--from-file",
                "evals/fixtures/neutral-starter-risk.json",
            )
            gates = ["all"]
        else:
            gates = local[profile]
        run("git", "add", "-A")
        run(
            "git",
            "-c",
            "user.name=Test",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-qm",
            "generated starter",
        )
        report[profile] = {}
        for gate in gates:
            flags = ["--template-test"] if A.full else []
            code = run("./scripts/validate", gate, *flags, check=False).returncode
            report[profile][gate] = "passed" if code == 0 else f"failed ({code})"
        if not A.full and profile == "java":
            p = run(
                "javac",
                "-d",
                "build",
                "src/main/java/org/example/Identity.java",
                check=False,
            )
            report[profile]["jdk_compile"] = "passed" if p.returncode == 0 else "failed"
        assert (q / "Dockerfile").is_file()
        assert (
            subprocess.check_output(
                ["git", "status", "--porcelain"],
                cwd=q,
                text=True,
            ).strip()
            == ""
        )
        print(profile, report[profile], flush=True)
        if A.report:
            A.report.write_text(json.dumps(report, indent=2) + "\n")
if any((s != "passed" for p in report.values() for s in p.values())):
    raise SystemExit(1)
print(
    "Full gate suite passed"
    if A.full
    else "Selected local gates passed; remaining gates not executed"
)
