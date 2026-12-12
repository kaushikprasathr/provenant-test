# 0001: Deny before the provider is called

- Status: accepted
- Decision: inspection runs in the route handler before `provider.complete`.
  A deny makes zero provider calls.
- Why: blocked data must never leave the gateway; the call counter makes this testable.
