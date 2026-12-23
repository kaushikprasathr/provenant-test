"""Security check: test our own Semgrep rules, then scan app/ and scripts/.

Usage: uv run python scripts/security_check.py
Exit 0: clean. Exit 1: findings, or one of our rules fails its own test. Exit 2: Semgrep could not run
(for example, no network: the p/python rules are downloaded from semgrep.dev on each run).

Semgrep runs in its own environment, because installing it next to the app would change the app's packages.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEMGREP = ["uv", "tool", "run", "--quiet", "--from", "semgrep==1.190.0", "semgrep"]
RULES = "semgrep/gateway.yml"  # our own rules; their examples are in semgrep/gateway.py
STEPS = [
    ("Our rules' own tests", ["scan", "--test", "--config", RULES, "semgrep/gateway.py"]),
    ("Scan", ["scan", "--error", "--strict", "--disable-nosem", "--quiet",
              "--config", RULES, "--config", "p/python", "app", "scripts"]),
]


def main() -> int:
    ignore_files = [*ROOT.glob(".semgrepignore"), *ROOT.glob("app/**/.semgrepignore"),
                    *ROOT.glob("scripts/**/.semgrepignore")]
    if ignore_files:
        print(f"Remove {', '.join(str(p.relative_to(ROOT)) for p in ignore_files)}: it hides files from this check.")
        return 1
    for name, args in STEPS:
        run = subprocess.run([*SEMGREP, *args, "--metrics=off"], cwd=ROOT, capture_output=True, text=True)
        if run.returncode != 0:
            print(f"{name}: failed (semgrep exit code {run.returncode})\n{run.stdout}{run.stderr}".strip())
            if run.returncode == 1:
                return 1
            print("Semgrep could not run. Check the network (it downloads rules from semgrep.dev) and semgrep/.")
            return 2
        print(f"{name}: passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
