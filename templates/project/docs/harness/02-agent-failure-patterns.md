# Agent Failure Patterns

## Review recurring failures

Run `python3 scripts/agent-loop.py --retrospective` after repeated failures or at
handoff. It groups local rounds by level, check name and status. A recurring name
is a lead only. Compare logs, commands and inputs before attributing a cause.

For a confirmed pattern, propose a minimal regression test or a specific rule.
Record the symptom, cause, sanitized reproduction, proposed prevention and owner
decision. Keep raw logs private. After review, reproduce the failure before the
fix, verify the fix and document the result here. Never relax an acceptance
criterion or automatically edit checks based on counts.

## Generic App Drift

Failure: the agent builds a generic version of the app instead of the project-specific MVP loop.

Sensor: check task scope against `docs/domain/PROJECT_RULES.md`.

## Placeholder Becomes Product Truth

Failure: placeholder examples become treated as final product content.

Sensor: review status fields and handoff notes.

## Infrastructure Creep

Failure: the agent adds broad backend, auth, deployment, AI API, or platform architecture before an approved task needs it.

Sensor: inspect changed files and dependency changes.

## Missing Harness Impact

Failure: the agent changes content, data, or user flow without updating harness assumptions.

Sensor: task and handoff must include harness impact.

## Path Drift

Failure: docs refer to files that do not exist or old project paths.

Sensor: path consistency checks in verification.
