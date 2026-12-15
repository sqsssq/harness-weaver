# {PROJECT_NAME}

{PROJECT_SUMMARY}.

## Project Context

- Domain: `{DOMAIN}`
- Primary user: `{PRIMARY_USER}`
- MVP focus: `{MVP_FOCUS}`

## Development Workflow

This project uses a PRD-first, task-based AI-assisted development workflow.

1. Read `AGENTS.md` and the relevant project rules.
2. Confirm the PRD and task scope.
3. Implement one small complete task.
4. Run verification.
5. Review the diff and prepare a human handoff.

## Recovery and review

In a generated project use Python 3.9+ on macOS or Linux. Keep the run ID across repairs.
Inspect a checkpoint with `python3 scripts/agent-loop.py --resume fix-01` and list
recurring failures with `python3 scripts/agent-loop.py --retrospective`.
Resume is read-only. Compare files manually outside Git roots. Named rounds block on
detected workspace changes. Write artifacts to HW_EVIDENCE_DIR and keep logs private.
Use the interpreter required by your project tests.

## Verification

Configure trusted checks in `config/harness.json` and follow `docs/meta/ITERATION_LOOP_GUIDE.md`.
Run `bash scripts/verify.sh --project` for product checks. The following commands check setup only.

```bash
bash scripts/verify.sh --instance
bash scripts/verify.sh --strict-instance
```

See `docs/harness/06-strict-readiness.md` for the readiness checklist.
