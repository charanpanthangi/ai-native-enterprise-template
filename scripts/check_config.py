import json
import pathlib
import tomllib
import xml.etree.ElementTree as ET

import yaml

R = pathlib.Path(__file__).resolve().parents[1]
files = list((R / ".github").rglob("*.yml")) + [
    R / ".pre-commit-config.yaml",
    R / ".engineering/semgrep.yml",
]
if (R / "copier.yml").is_file():
    files.append(R / "copier.yml")
for f in files:
    with f.open() as s:
        assert yaml.safe_load(s) is not None, f
for f in [
    R / ".engineering/quality-policy.json",
    R / ".engineering/project-profile.json",
    R / ".engineering/project-risk.json",
    R / ".claude/settings.json",
    R / ".codex/hooks.json",
    R / ".devcontainer/devcontainer.json",
    *list((R / ".engineering/profiles").glob("*.json")),
]:
    json.loads(f.read_text())
for f in [R / ".codex/config.toml", R / ".gitleaks.toml"]:
    tomllib.loads(f.read_text())
for f in (R / "starters/java").glob("*.xml"):
    ET.parse(f)
print("Configuration syntax checked:", len(files), "YAML files plus JSON, TOML and XML")
