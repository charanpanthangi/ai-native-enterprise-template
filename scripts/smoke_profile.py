# Isolated toolchain smoke, not full project gates.
import argparse
import pathlib
import subprocess
import sys
import tempfile

p = argparse.ArgumentParser()
p.add_argument("profile", choices=["python", "javascript", "typescript", "java", "go"])
a = p.parse_args()
with tempfile.TemporaryDirectory() as d:
    r = pathlib.Path(d)

    def run(*cmd):
        subprocess.run(cmd, cwd=r, check=True, timeout=90)

    if a.profile == "python":
        (r / "test_smoke.py").write_text(
            "import unittest\nclass Smoke(unittest.TestCase):\n def test_add(self): self.assertEqual(1+1,2)\n"
        )
        run(sys.executable, "-m", "unittest", "discover")
    elif a.profile == "javascript":
        (r / "smoke.test.js").write_text(
            "const assert=require('node:assert/strict');require('node:test')('add',()=>assert.equal(1+1,2));"
        )
        run("node", "--check", "smoke.test.js")
        run("node", "--test", "smoke.test.js")
    elif a.profile == "typescript":
        (r / "smoke.ts").write_text(
            "const n: number = 1+1; if (n !== 2) throw Error();"
        )
        run("tsc", "--strict", "smoke.ts")
        run("node", "smoke.js")
    elif a.profile == "java":
        (r / "Smoke.java").write_text(
            "class Smoke { public static void main(String[] a) { if (1+1!=2) throw new AssertionError(); }}"
        )
        run("javac", "Smoke.java")
        run("java", "Smoke")
    else:
        (r / "go.mod").write_text("module smoke\n\ngo 1.20\n")
        (r / "smoke_test.go").write_text(
            'package smoke\nimport "testing"\nfunc TestAdd(t *testing.T){if 1+1!=2 {t.Fatal("bad")}}\n'
        )
        run("go", "test", "./...")
