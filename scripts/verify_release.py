import argparse
import hashlib
import json
import pathlib
import re
import subprocess

p = argparse.ArgumentParser()
p.add_argument("directory")
p.add_argument("--repo", required=True)
p.add_argument("--commit", required=True)
a = p.parse_args()
r = pathlib.Path(a.directory)
d = json.loads((r / "manifest.json").read_text())
if not re.fullmatch("[0-9a-f]{40}", a.commit) or d["commit"] != a.commit:
    raise SystemExit("Unexpected release commit")
if set(d["sha256"]) != {"application.zip", "sbom.json", "validation.json"}:
    raise SystemExit("Invalid manifest file set")
for name, expected in d["sha256"].items():
    f = r / name
    if f.is_symlink() or hashlib.sha256(f.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Hash mismatch: {name}")
for name in ("application.zip", "sbom.json", "manifest.json", "validation.json"):
    subprocess.run(
        [
            "gh",
            "attestation",
            "verify",
            str(r / name),
            "--repo",
            a.repo,
            "--signer-workflow",
            f"{a.repo}/.github/workflows/release.yml",
            "--source-digest",
            a.commit,
        ],
        check=True,
        timeout=120,
    )
print(
    "Release identity, digests and signed provenance verified; deployment requires separate authorization."
)
