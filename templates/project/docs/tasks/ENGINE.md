# Task engine

## Requirement changes

Opt in with a proposed JSON change outside the generated history, for example
in a local proposal file. Start at revision zero. Use the current revision from
`python3 scripts/specs.py show` for subsequent changes.

```json
{
  "id": "C1", "base": 0, "reason": "Make reports portable",
  "add": {"REQ-01": {"text": "Export the filtered rows as CSV", "checks": ["export"]}},
  "modify": {}, "remove": []
}
```

Modify replaces a requirement with the same shape. Remove lists IDs. Keep the
PRD narrative and task links aligned. Run `python3 scripts/specs.py preview proposal.json`
to check the proposed state against managed tasks and configured check names.
After scope approval use `python3 scripts/specs.py archive proposal.json` to atomically
record the decision in docs/prd/changes.json. Track this history with the project.
Use history to inspect decisions and analyze to recheck current coverage.
Cancelled tasks supply no coverage. Done tasks may retain retired IDs.
Coverage measures declared links only. Review meaning and implementation separately.

## Task metadata

To opt in, keep exactly one Status section from the task template and add a
JSON block like this to a Markdown file in docs/tasks. Plain notes are listed
as unmanaged on stderr. No project tasks are created by initialization.

~~~harness-task
{
  "id": "EXPORT",
  "priority": "high",
  "risk": "medium",
  "depends_on": [],
  "requirements": ["REQ-01"],
  "verification": {"required": ["unit", "export"], "optional": ["visual"]}
}
~~~

Use high, medium or low priority and risk. Only Done dependencies release work.
Cancelled dependencies remain unresolved until the plan changes. Duplicate IDs,
unknown dependencies and cycles block scheduling. Review requirements against the PRD.

Run `python3 scripts/tasks.py status`, ready, blocked or next. Add --json for
automation. Next continues an eligible In Progress task first, then orders ready
tasks by priority and ID. Concurrent candidates still need a scope conflict review.
No command dispatches agents or commits code.

Use `python3 scripts/tasks.py set EXPORT "In Progress"` to record an authorized
transition. Follow Draft, Ready, In Progress, Review Ready, Approved, Committed,
Done in order. Move unfinished work to Blocked or Cancelled as needed. Resume
Blocked work through Ready. Return Review Ready to In Progress for corrections.
Record approval and commit only after they occur. The command edits status only
and cannot establish human consent or verify a Git commit.

With the loop module installed, use `python3 scripts/agent-loop.py --task EXPORT --run export-01`
while Ready or In Progress. Keep the task ID on resume. Check names must match
project configuration. Required project checks take precedence. Only request
review after inspecting evidence. A task file without verification can be scheduled
but cannot start a task-bound run.

## Review by risk

Choose risk before implementation. Low or omitted risk preserves the existing
manual approval flow for routine edits. Medium (product behavior) requires a
review file covering every requirement. High (permissions, data loss, migrations)
also requires archived requirements and an independent reviewer. Assign a human
or separate agent to inspect the patch, run logs, manual behavior and regressions.
Never generate an acceptance on behalf of that reviewer. Identifiers are declared
locally and cannot authenticate people. Human authorization remains separate.

Use the tasks and loop modules together in a Git root. Keep .harness/runs/ ignored.
Pass the same author when resuming. After successful verification generate the
packet and give the reviewer access to the matching workspace and local evidence.

```bash
python3 scripts/agent-loop.py --task EXPORT --run export-01 --author implementer
python3 scripts/tasks.py set EXPORT "Review Ready"
python3 scripts/review.py packet EXPORT export-01
```

The reviewer records a private .harness/runs/export-01/review.json containing
the packet digest, reviewer identifier, decision (accept or changes), findings
(list open issues) and acceptance (object mapping each requirement ID to a
nonempty observation). Example of a request for changes:

```json
{"digest":"digest-from-packet","reviewer":"qa","decision":"changes",
 "findings":["Missing final row"],"acceptance":{"REQ-01":"Expected 10 rows but observed 9"}}
```

For changes, return to In Progress, repair and use a new run ID. Require fresh
review after edits. For acceptance check the packet with
`python3 scripts/review.py check EXPORT export-01`. Only after human approval
record `python3 scripts/tasks.py set EXPORT Approved --review export-01`.
The validation binds the latest round, Git-visible content, raw evidence hashes
and review observations. Keep ignored inputs under separate manual review.
