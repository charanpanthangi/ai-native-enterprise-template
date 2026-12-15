import subprocess
import sys

p = subprocess.run(["gofmt", "-l", "."], capture_output=True, text=True)
print(p.stdout, end="")
sys.exit(p.returncode or bool(p.stdout.strip()))
