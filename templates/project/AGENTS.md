# AGENTS.md

`{PROJECT_NAME}` uses a PRD-first, task-based, harness-oriented AI development workflow with Codex.

Customize project-specific rules and PRD files before starting implementation.

## Project Context

- Project name: `{PROJECT_NAME}`
- Domain: `{DOMAIN}`
- Primary user: `{PRIMARY_USER}`
- Current MVP focus: `{MVP_FOCUS}`
- Explicit non-goals: `{NON_GOALS}`

Do not treat this project as a generic app. Read `docs/domain/PROJECT_RULES.md` for project-specific quality rules and failure modes.

## Core Workflow

```text
Idea / PRD
-> Task breakdown
-> Implement one small task
-> Run project checks and repair within the loop limits
-> Review diff
-> Human handoff
-> Human approval
-> Commit only after approval
```

## Workflow Modules

| Situation | Required Guide |
| --- | --- |
| User gives a vague product idea | `docs/meta/PRD_GENERATOR.md` |
| User asks to split PRD into tasks | `docs/meta/TASK_BREAKDOWN_GUIDE.md` |
| Find ready work and verify a managed task | `docs/tasks/ENGINE.md` |
| Preview requirement changes or request independent review | `docs/tasks/ENGINE.md` |
| User asks to implement a task | `docs/meta/TASK_EXECUTION_GUIDE.md` |
| Verify and repair a product change | `docs/meta/ITERATION_LOOP_GUIDE.md` |
| Investigate recurring failures | `docs/harness/02-agent-failure-patterns.md` |
| User changes or expands scope | `docs/meta/CHANGE_REQUEST_GUIDE.md` |
| User asks to verify implementation | `docs/meta/VERIFICATION_GUIDE.md` |
| User asks to review changed diff | `docs/meta/DIFF_REVIEW_GUIDE.md` |
| User asks for review-ready summary | `docs/meta/HUMAN_HANDOFF_GUIDE.md` |
| User approves and asks to commit | `docs/meta/COMMIT_GUIDE.md` |

## Repository Map

```text
docs/prd/       product direction and MVP boundaries
docs/tasks/     small implementation tasks
docs/meta/      reusable AI development workflow
docs/harness/   harness maturity, sensors, and failure patterns
docs/domain/    project-specific guardrails
docs/design.md  project-specific design standards
config/         initialization config examples
scripts/        verification entry points
```

## Working Agreements

- Keep the MVP focused on `{MVP_FOCUS}`.
- Keep project-specific quality rules in `docs/domain/PROJECT_RULES.md`.
- Keep project-specific design standards in `docs/design.md`.
- Implement one small complete task at a time.
- Track task status using `docs/tasks/README.md`; do not call work done just because implementation is complete.
- Every task must have acceptance criteria and a verification method.
- If a task changes product behavior, update the relevant PRD or decision log in the same change set.
- If a user request changes scope, classify it with `docs/meta/CHANGE_REQUEST_GUIDE.md` before absorbing it into the current task.
- Run available verification before handoff.
- Do not commit without human approval.
- After the user approves a change or asks to commit, commit the relevant verified change set and push it to the current remote branch unless the user explicitly says not to push.

## Autonomy and Existing Work

- Check the working tree before editing. Preserve unrelated changes, secrets and local settings.
- Make routine implementation decisions within the approved scope. Reuse existing authorization.
- Resolve recoverable failures within the same task. Escalate conflicting edits, scope changes,
  irreversible actions outside authorization or missing decisions that affect correctness.
- Avoid unrelated refactors. Stage only reviewed changes for this task.

## Context and Implementation

When continuing work, follow `docs/meta/CONTEXT_GUIDE.md` before editing.

Load the task and its references first. Follow relevant code, tests and decision records
as needed. On return, compare prior evidence with the current files before relying on it.

Before implementing a task, the agent must:

1. Read the relevant task file in `docs/tasks/`.
2. Read the PRD files referenced by the task.
3. Read relevant domain rules in `docs/domain/`.
4. Read relevant design standards in `docs/design.md` when UI or experience is affected.
5. Read relevant harness rules in `docs/harness/`.
6. Restate the task scope.
7. Confirm what is out of scope.
8. Implement the smallest complete slice.

## Verification

For product changes follow `docs/meta/ITERATION_LOOP_GUIDE.md` with one run ID per task attempt.
For structure only use:

```bash
bash scripts/verify.sh
```

## Verification Integrity

- Keep the same run ID across repairs. Stop on a terminal decision and report the reason.
- Never weaken acceptance criteria, remove failing coverage or fabricate evidence to get a pass.
- Report skipped, blocked and manual checks separately. Manual observations cannot replace required automated checks.

## Definition of Done

Before marking Review Ready, match each acceptance criterion to current evidence,
confirm all required checks passed, inspect the diff and update affected documentation.
Report limitations and remaining decisions. A successful loop alone does not approve work.
Follow the task lifecycle through human approval and commit before marking Done.
