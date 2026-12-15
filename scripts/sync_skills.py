import argparse
import pathlib
import shutil
import sys

r = pathlib.Path(__file__).resolve().parents[1]
a = r / ".agents/skills"
b = r / ".claude/skills"
p = argparse.ArgumentParser()
p.add_argument("--check", action="store_true")
args = p.parse_args()


def files(d):
    return {str(p.relative_to(d)): p.read_bytes() for p in d.rglob("*") if p.is_file()}


if args.check:
    sys.exit(0 if files(a) == files(b) else 1)
b.mkdir(parents=True, exist_ok=True)
for p in a.iterdir():
    if p.is_dir():
        shutil.copytree(p, b / p.name, dirs_exist_ok=True)
if files(a) != files(b):
    sys.exit("Extra adapter files: review and remove manually")
