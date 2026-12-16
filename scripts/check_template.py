import json
import pathlib
import re
import subprocess
import sys
import tomllib

from risk_policy import load_policy

R = pathlib.Path(__file__).resolve().parents[1]


def load(p):
    return json.loads((R / p).read_text())


load_policy()
registry = load(".engineering/skill-registry.json")["skills"]
assert len(registry) == len(set(registry)) == 12
assert {p.name for p in (R / ".agents/skills").iterdir() if p.is_dir()} == set(registry)
for s in registry:
    p = R / ".agents/skills" / s / "SKILL.md"
    text = p.read_text()
    assert (
        text.startswith("---\n")
        and f"name: {s}\n" in text
        and ("## Guardrails" in text)
    )
    assert (p.parent / "references/checklist.md").is_file()
    assert (p.parent / "assets/report-template.md").is_file()
policy = load(".engineering/quality-policy.json")
required = set(policy["required"]) - {"security", "docs"}
assert policy["required"] == [
    "lint",
    "format",
    "typecheck",
    "test",
    "coverage",
    "build",
    "security",
    "docs",
]
assert (
    1 <= policy["context_max_age_days"] <= 90
    and 0 < policy["context_max_bytes"] <= 20000
)
profiles = {"python", "javascript", "typescript", "java", "go"}
assert {p.stem for p in (R / ".engineering/profiles").glob("*.json")} == profiles
for name in profiles:
    o = load(f".engineering/profiles/{name}.json")
    assert set(o) == required
    assert all(
        (
            isinstance(
                cmds,
                list,
            )
            and cmds
            and all(
                (
                    isinstance(
                        c,
                        list,
                    )
                    and c
                    and all(
                        (
                            isinstance(
                                x,
                                str,
                            )
                            and x
                            for x in c
                        )
                    )
                    for c in cmds
                )
            )
            for cmds in o.values()
        )
    )
    assert (R / "starters" / name / "Dockerfile").is_file()
for spec in load(".engineering/tool-versions.json")["binaries"].values():
    assert re.fullmatch(
        "[0-9a-f]{64}",
        spec["sha256"],
    ) and spec["pin_source"].startswith("https://")
for p in [
    ".claude/settings.json",
    ".codex/hooks.json",
    ".engineering/tool-versions.json",
    ".engineering/project-profile.json",
    ".devcontainer/devcontainer.json",
]:
    load(p)
tomllib.loads((R / ".codex/config.toml").read_text())
tomllib.loads((R / ".gitleaks.toml").read_text())
for p in (R / ".github/workflows").glob("*.yml"):
    for ref in re.findall("(?m)^\\s*(?:-\\s*)?uses:\\s*([^\\s#]+)", p.read_text()):
        if not ref.startswith("./"):
            assert re.fullmatch("[^@]+@[0-9a-f]{40}", ref), (p, ref)
subprocess.run(
    [sys.executable, str(R / "scripts/sync_skills.py"), "--check"],
    check=True,
)
print("Template structure, action pin syntax, policy and adapter parity passed")
