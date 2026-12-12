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
- Every acceptance criterion gets an automated test.
- Never log or return raw secrets or personal data.
- Don't commit, push, or change CI or `.github/`. The factory host does Git.
- When you finish a feature, add or update `docs/features/<brief-file-name>.md`
  (what it does, rule IDs, files, tests, assumptions).

## Commands
- Tests: `uv run pytest -q` (install uv with `pip install uv` if missing).
