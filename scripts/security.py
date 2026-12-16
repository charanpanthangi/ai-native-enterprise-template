"""Real scanners, no offline success or manual PASS; generated output is ignored by Git."""

import json
import pathlib
import subprocess
import sys

R = pathlib.Path(__file__).resolve().parents[1]
OUT = R / ".evidence"
OUT.mkdir(exist_ok=True)
# Exclude non-application fixtures and vendored tool caches from application SBOM and scanner scope.
excludes = [
    ".evidence",
    ".tools",
    ".venv",
    ".git",
    "starters",
    "evals/fixtures",
    ".claude/skills",
]
scan_paths = [
    p
    for p in (
        "src",
        "tests",
        "cmd",
        "scripts",
        "infrastructure",
        "config",
    )
    if (R / p).is_dir()
]
commands = [
    [
        "gitleaks",
        "git",
        "--redact",
        "--no-banner",
        "--report-format",
        "json",
        "--report-path",
        ".evidence/gitleaks-history.json",
        ".",
    ],
    [
        "gitleaks",
        "dir",
        "--redact",
        "--no-banner",
        "--report-format",
        "json",
        "--report-path",
        ".evidence/gitleaks-tree.json",
        ".",
    ],
    [
        "semgrep",
        "scan",
        "--config",
        ".engineering/semgrep.yml",
        "--error",
        "--metrics=off",
        "--json",
        "--output",
        ".evidence/semgrep.json",
        *scan_paths,
    ],
    [
        "trivy",
        "fs",
        "--scanners",
        "vuln,misconfig",
        "--severity",
        "HIGH,CRITICAL",
        "--exit-code",
        "1",
        "--format",
        "json",
        "--output",
        ".evidence/trivy.json",
        *sum((["--skip-dirs", x] for x in excludes), []),
        ".",
    ],
    [
        "syft",
        "dir:.",
        "-o",
        "cyclonedx-json=.evidence/sbom.json",
        *sum((["--exclude", "./" + x + "/**"] for x in excludes), []),
    ],
]
if json.loads((R / ".engineering/project-profile.json").read_text())["containerized"]:
    commands += [
        ["docker", "build", "-t", "ai-native-local:validation", "."],
        [
            "trivy",
            "image",
            "--severity",
            "HIGH,CRITICAL",
            "--exit-code",
            "1",
            "--format",
            "json",
            "--output",
            ".evidence/container.json",
            "ai-native-local:validation",
        ],
    ]
failed = False
for cmd in commands:
    try:
        failed |= subprocess.run(cmd, cwd=R, timeout=900, check=False).returncode != 0
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"{cmd[0]} failed: {exc}", file=sys.stderr)
        failed = True
try:
    sbom = json.loads((OUT / "sbom.json").read_text())
    if sbom.get("bomFormat") != "CycloneDX" or not sbom.get("specVersion"):
        failed = True
except (OSError, ValueError):
    failed = True
sys.exit(int(failed))
