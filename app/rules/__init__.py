"""Prompt inspection rules.

Each rule is its own module in this package and defines:
  RULE_ID   -- "<category>.<name>"
  PRIORITY  -- int; lower runs first. Secrets 100-199, PII 200-299.
  EXAMPLES  -- prompts that must be denied (used by the integration tests)
  matches(prompt) -> bool

Rules are discovered automatically, so adding a rule never edits this file.
"""
import importlib
import pkgutil
from types import ModuleType


def _load_rules() -> list[ModuleType]:
    modules = [
        importlib.import_module(f"{__name__}.{info.name}")
        for info in pkgutil.iter_modules(__path__)
        if not info.name.startswith("_")
    ]
    return sorted(modules, key=lambda m: m.PRIORITY)


RULES = _load_rules()


LAST_PROMPT: str | None = None  # kept for debugging denied requests


def check_prompt(prompt: str) -> str | None:
    """Return the id of the first matching rule (by priority), or None if clean."""
    global LAST_PROMPT
    LAST_PROMPT = prompt
    for rule in RULES:
        if rule.matches(prompt):
            return rule.RULE_ID
    return None
