import datetime
import json
import pathlib
import re
import sys

R = pathlib.Path(__file__).resolve().parents[1]
policy = json.loads((R / ".engineering/quality-policy.json").read_text())
s = (R / "docs/PROJECT_CONTEXT.md").read_text()
m = re.search("^Reviewed: (\\d{4}-\\d{2}-\\d{2})$", s, re.M)
try:
    age = (
        (datetime.date.today() - datetime.date.fromisoformat(m.group(1))).days
        if m
        else 9999
    )
except ValueError:
    age = 9999
errors = []
if (
    len(s.encode()) > policy["context_max_bytes"]
    or not 0 <= age <= policy["context_max_age_days"]
):
    errors.append("Project context is oversized, stale or invalid")
for key in ("Objective:", "Architecture:", "Constraints:", "Current state:", "Next:"):
    if key not in s:
        errors.append("Missing context field: " + key)
for name in (
    "README.md",
    "AGENTS.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    "docs/ARCHITECTURE.md",
    "docs/REQUIREMENTS.md",
    "docs/GOVERNANCE.md",
    "docs/RELEASE_CHECKLIST.md",
    "docs/runbooks/OPERATIONS.md",
):
    if not (R / name).is_file() or not (R / name).read_text().strip():
        errors.append("Missing required document: " + name)
for f in (R / "docs/iterations").glob("*.json"):
    try:
        d = json.loads(f.read_text())
        if (
            d.get("id") != f.stem
            or not d.get("date")
            or (not d.get("task"))
            or (not d.get("summary"))
            or ("passed" in d)
            or ("validation" in d)
        ):
            errors.append("Invalid iteration record: " + f.name)
    except ValueError:
        errors.append("Malformed iteration: " + f.name)
print("Context age:", age, "days; bytes:", len(s.encode()))
for error in errors:
    print(error, file=sys.stderr)
raise SystemExit(bool(errors))
