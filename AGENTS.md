# Agent guide: provenant-test

Read this first on every run. It is the factory's base knowledge for this repo.

## What this repo is
A miniature of Provenant's gateway. `POST /prompt` checks a prompt against rules,
denies (403) before any provider call, or forwards it to the provider.

## Read before planning
- `docs/knowledge/` — base knowledge: architecture, conventions, glossary.
- `docs/decisions/` — decisions already made. Follow them; don't reopen them.
- `docs/features/` — what earlier briefs built. New work extends it.
- The brief for this run (in `briefs/`).

## Rules
- Stay inside the brief's scope. List assumptions instead of guessing silently.
- Keep all existing tests passing; never edit an existing test to make it pass.
- Tests come first. The factory's tester writes the tests for a brief before the code;
  the builder makes them pass and does not change `tests/`.
- `hypothesis` (property-based tests: many generated inputs) and `pytest-cov` (coverage)
  are available as dev dependencies.
- Every acceptance criterion gets an automated test. In structured briefs the criteria
  are numbered (`AC-1`, `AC-2`...); name each test `test_acN_<what>` so criteria trace to tests.
- Never log or return raw secrets or personal data.
- Don't commit, push, or change CI or `.github/`. The factory host does Git.
- When you finish a feature, add or update `docs/features/<brief-file-name>.md`
  (what it does, rule IDs, files, tests, assumptions).

## One file per feature (so parallel features don't conflict)
Two people may run the factory on different briefs at the same time. Keep each
feature in its own files:
- A new rule is a new module `app/rules/<name>.py` with `RULE_ID`, `PRIORITY`,
  `EXAMPLES` and `matches()`. Rules are discovered automatically: don't edit
  `app/rules/__init__.py` or other rules' modules.
- Feature tests (written by the factory's tester) go in a new file
  `tests/test_<brief-file-name>.py` (dashes become underscores). Use `tests/helpers.py`; don't edit it or other features' test files.
- Pick a `PRIORITY` not used by another rule (see `docs/knowledge/conventions.md`).
- `tests/integration/` checks all rules together and picks up new rules
  automatically. Only add a case there if the brief asks for cross-feature behavior.
- If the brief truly needs a shared file changed, say so in the plan as an assumption.

## Commands
- Tests: `uv run pytest -q` (install uv with `pip install uv` if missing).
- Code check: `uv run ruff check .` must pass; CI runs it on every PR. Fix what it finds. Don't silence it
  with `# noqa` or by changing its settings unless the finding is wrong; then say why in the PR or your reply.
  The tester runs it on its own test files and fixes findings before handing over. The builder doesn't edit
  `tests/`: if a finding is there, report it.
- Type check: `uv run mypy` must pass; CI runs it on every PR. It checks `app/` and `scripts/`. Give new functions
  type hints. Fix an error in the code; don't hide it with `# type: ignore`, `Any`, `cast` or by changing mypy's
  settings unless mypy is wrong, and then say why in the PR or your reply.
- Security check: `uv run python scripts/security_check.py` must pass; CI runs it on every PR. It runs our own
  rules in `semgrep/` with Opengrep, which follows a caller's text into helper functions and other files, and public
  Python rules with Semgrep. Call the provider only in the route handler, right after `check_prompt`. Fix what the
  check finds in the code. Never use `# nosemgrep`, `# noopengrep` or `.semgrepignore`, and don't change `semgrep/`
  or the script, unless the brief asks for it. If a finding is wrong, say why in your reply.
- API check: `tests/tooling/test_api_check.py` runs with the normal tests. It sends generated requests to every endpoint
  and compares the replies with the API description. Describe every status code an endpoint can return with
  `response_model=` and `responses=`, each with a model from `app/replies.py`. Don't change this test, add Schemathesis
  settings or leave an endpoint out of the description to make it pass.
