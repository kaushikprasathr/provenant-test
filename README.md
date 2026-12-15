# provenant-test

Test product repo for the lean AI software factory. A miniature of Provenant's gateway.

- Agents: start with `AGENTS.md`.
- Tests: `uv run pytest -q`
- Changes arrive as factory PRs (`factory/<run-id>` branches) and need human review.
- New feature? Open Claude Code here and run `/new-brief <idea>`. It interviews you, writes a
  structured brief from `briefs/TEMPLATE.md`, and opens a brief PR. CI checks the format.
