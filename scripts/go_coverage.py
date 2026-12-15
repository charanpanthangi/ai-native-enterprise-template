import re
import subprocess
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as d:
    p = str(Path(d) / "coverage.out")
    subprocess.run(["go", "test", "-coverprofile=" + p, "./..."], check=True)
    r = subprocess.check_output(["go", "tool", "cover", "-func=" + p], text=True)
    print(r)
    m = re.search("total:.*?([0-9.]+)%", r)
    sys.exit(0 if m and float(m.group(1)) >= 80 else 1)
