# 0002: One file per feature, rules discovered automatically

- Status: accepted
- Decision: each rule is its own module in `app/rules/`, found automatically and
  ordered by `PRIORITY`. Each brief's tests go in their own test file.
  Cross-feature checks live in `tests/integration/`.
- Why: two founders run the factory in parallel. Shared files (one rules module,
  one test file) caused Git conflicts on every pair of features.
- Consequence: a priority clash or a broken combination is caught by the integration
  tests when the second PR is updated with main, not by a Git conflict.
