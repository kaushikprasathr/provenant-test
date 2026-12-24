"""Schemathesis: send generated requests to every endpoint and check the replies against the API's own description.

It finds crashes, undescribed status codes and replies of the wrong shape. It doesn't know our product rules
(for example, which prompts to deny), so those still need their own tests.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_every_endpoint_keeps_its_promises():
    # The fixed seed makes a failure repeatable, and keeps unrelated PRs from failing by chance.
    run = subprocess.run(
        [sys.executable, "-m", "schemathesis.cli", "run", "/openapi.json", "--app", "app.main:app",
         "--max-examples", "100", "--seed", "1", "--no-color"],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )
    assert run.returncode == 0, (run.stdout + run.stderr)[-4000:]
