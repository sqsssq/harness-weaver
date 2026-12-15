# Agent verification loop

Use one run per approved implementation task. The agent makes edits between rounds.
Python 3.9+ on macOS or Linux is needed for project checks only.

## Configure checks

Review project commands before running them. They execute with your local permissions
from the project root, with no implicit shell. Keep secrets out of arguments and logs.
For example, a Python project with a tests directory can use this in `config/harness.json`.

```json
{
  "max_iterations": 8,
  "max_repeated_failures": 3,
  "max_no_progress": 2,
  "timeout_seconds": 300,
  "checks": [
    {"level": "L2", "name": "unit", "argv": ["python3", "-m", "unittest", "discover", "-s", "tests"]}
  ]
}
```

L0 runs strict readiness by default. Selective installs may set `structure_argv` to
null to explicitly skip the scaffold gate, or supply a trusted argument array.
An existing verifier can run as a configured check. Review its flags before use.
Configure L1 static checks, L2 unit tests, L3 integration
or end-to-end checks, L4 UI checks and L5 PRD acceptance as relevant. Each configured
command is required and has its own timeout. Use unique names. Add
`"evidence": ["screen.png"]` to require a nonempty file written by the check into
its fresh `HW_EVIDENCE_DIR`. The agent must inspect content and confirm test coverage.
Unconfigured levels are SKIPPED. An empty check list blocks project verification.
For a single CI run use `python3 scripts/agent-loop.py`. Standard scaffolds also
support `bash scripts/verify.sh --project`. Custom verification scripts keep their original interface.

## Acceptance contracts

Set verification in the project config or pass --contract with a JSON file containing
`{"required":["unit","acceptance"],"optional":["visual"]}`. Use the same file on
resume. Missing required names block review. Required project names take precedence.
Only explicitly optional checks can fail without blocking. Inspect their results.

For pytest or Vitest configure the JUnit reporter to write suite.xml in the fresh
HW_EVIDENCE_DIR and set `"junit":"suite.xml"` on that check. A wrapper may read
the environment variable. No shell expansion occurs in argv. Invalid, empty,
skipped or shrinking suites block required checks. Progress uses failing case IDs
and counts when available, falling back to check names for other commands.

## Execute

1. Map each acceptance criterion to a command or manual observation. Confirm scope,
   exclusions and required evidence. Stop on ambiguity that affects correctness.
2. Implement the smallest change. Choose a unique run ID and keep it across repairs.
   Run `python3 scripts/agent-loop.py --run search-fix-01` using your ID.
3. Read the printed directory's report.json and per-check output.log. Keep the local
   .harness/runs/ directory private. Record the round, failure, change and result in handoff.
4. RETRY (exit 1) means diagnose the failed checks, make a scoped repair and return to
   step 2 with the same ID. Never weaken checks or expand scope to get a pass.
5. Exit 2 stops the run. BLOCKED covers missing tools, timeouts, missing evidence and
   invalid configuration. Stop at the iteration limit, consecutive identical failed check
   sets or rounds without a new lowest failure count. The first round sets the baseline.
   Report the blocker and next action. Review before starting another run.
6. REVIEW_READY (exit 0) means all configured checks passed. Inspect the diff, skipped
   levels and manual evidence against every criterion before marking the task Review Ready.
   Stop for human review if coverage is incomplete or scope changed. Never automatically
   start another task, commit or push from the loop.

For documentation-only tasks, use the applicable structural checks and manual review.
Report exactly what was checked. A structural pass alone cannot establish product behavior.
