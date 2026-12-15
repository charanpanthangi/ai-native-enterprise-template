"""Verify committed container pins against registry bytes and Linux/amd64 pulls."""

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")


def references(root):
    pins = json.loads((root / ".engineering/image-pins.json").read_text())
    declared = {f"{name}@{spec['digest']}" for name, spec in pins.items()}
    for reference in declared:
        if not DIGEST.fullmatch(reference.rsplit("@", 1)[1]):
            raise ValueError(f"Invalid image digest: {reference}")
    used = set()
    for path in [*root.glob("starters/*/Dockerfile"), root / "Dockerfile"]:
        if path.is_file():
            for line in path.read_text().splitlines():
                if line.upper().startswith("FROM "):
                    used.add(line.split()[1])
    devcontainer = root / ".devcontainer/devcontainer.json"
    used.add(json.loads(devcontainer.read_text())["image"])
    if not used <= declared:
        raise ValueError(f"Undeclared base image: {sorted(used - declared)}")
    return sorted(declared)


def docker(*args):
    return subprocess.check_output(["docker", *args], timeout=900)


def verify(reference):
    expected = reference.rsplit("@", 1)[1]
    raw = docker("buildx", "imagetools", "inspect", "--raw", reference)
    observed = "sha256:" + hashlib.sha256(raw).hexdigest()
    if observed != expected:
        raise ValueError(f"Manifest digest mismatch for {reference}: {observed}")
    manifest = json.loads(raw)
    descriptors = manifest.get("manifests")
    if descriptors is not None and not any(
        item.get("platform", {}).get("os") == "linux"
        and item.get("platform", {}).get("architecture") == "amd64"
        for item in descriptors
    ):
        raise ValueError(f"No Linux/amd64 manifest for {reference}")
    docker("pull", "--platform", "linux/amd64", reference)
    image = json.loads(docker("image", "inspect", reference))[0]
    if (image.get("Os"), image.get("Architecture")) != ("linux", "amd64"):
        raise ValueError(f"Pulled image platform mismatch for {reference}")
    return {
        "reference": reference,
        "manifest_digest": observed,
        "manifest_kind": "index" if descriptors is not None else "manifest",
        "platform": "linux/amd64",
        "image_id": image["Id"],
    }


def main():
    output = ROOT / ".evidence/image-pins.json"
    output.unlink(missing_ok=True)
    results = []
    for reference in references(ROOT):
        result = verify(reference)
        results.append(result)
        print(f"Verified manifest and pull: {reference}", flush=True)
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(results, indent=2) + "\n")
    print("All committed image pins verified; signatures and scans are separate.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Image verification failed: {exc}") from None
