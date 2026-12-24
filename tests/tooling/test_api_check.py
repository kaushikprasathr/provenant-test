"""Schemathesis: send requests to the API and check the replies against the API's own description.

It finds crashes, undescribed status codes and replies of the wrong shape. It doesn't know our product rules
(for example, which prompts to deny), so those still need their own tests.
"""
import subprocess
import sys
from pathlib import Path

import pytest
import schemathesis

from app.main import app
from app.rules import RULES

ROOT = Path(__file__).resolve().parents[2]


def test_every_endpoint_keeps_its_promises(tmp_path):
    # An empty settings file of our own: a schemathesis.toml in the repo can't switch checks off.
    config = tmp_path / "schemathesis.toml"
    config.write_text("")
    # The fixed seed makes a failure repeatable, and keeps unrelated PRs from failing by chance.
    run = subprocess.run(
        [sys.executable, "-m", "schemathesis.cli", "--config-file", str(config), "run", "/openapi.json",
         "--app", "app.main:app", "--max-examples", "100", "--seed", "1", "--no-color"],
        cwd=ROOT, capture_output=True, text=True, timeout=300,
    )
    assert run.returncode == 0, (run.stdout + run.stderr)[-4000:]


@pytest.mark.parametrize("rule", RULES, ids=lambda rule: rule.RULE_ID)
def test_a_denied_prompt_gets_the_described_reply(rule):
    # Generated text almost never matches a rule, so the deny reply needs real examples.
    # Default settings, for the same reason as above.
    schema = schemathesis.openapi.from_asgi("/openapi.json", app, config=schemathesis.Config())
    operation = schema["/prompt"]["POST"]
    response = operation.Case(body={"prompt": rule.EXAMPLES[0]}).call_and_validate()
    assert response.status_code == 403
