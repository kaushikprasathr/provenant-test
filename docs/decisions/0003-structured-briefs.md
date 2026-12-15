# 0003: Structured briefs, written by interview

- Status: accepted
- Decision: new briefs use `briefs/TEMPLATE.md`, whose fields follow Deb's briefing
  (section 3.2): product intent, users & roles, modules, requirements, tenancy & data,
  security, NFRs, stack, acceptance criteria, out of scope, plus assumptions and open
  questions. Founders write them with the `/new-brief` Claude Code skill, which reads the
  knowledge base and interviews them until nothing is left open. CI rejects briefs with
  missing sections, unnumbered criteria, or open questions.
- Why: the factory plans and builds without a human in the loop, so gaps in a brief become
  silent guesses in code. The briefing requires a structured brief, asking about missing
  fields, labelled assumptions, and tracing criteria to tests.
- Consequence: criteria are numbered (`AC-n`) and tests are named `test_acN_...`.
  Briefs 001-003 keep their old free-form format.
