# Returning to a task

Find the approved task, its acceptance criteria, referenced PRD and the last run ID
in the handoff or local .harness/runs/ directory. Confirm the ID belongs to this task.
Inspect the latest round with `python3 scripts/agent-loop.py --resume fix-01`.
This reads a checkpoint. It never edits files or executes project checks.

MATCH covers tracked and nonignored file contents in a Git root. Inspect ignored
inputs and environment changes separately. CHANGED or UNKNOWN requires manual
comparison of current files, diff, task scope and logs. Treat old results as stale.
Read only relevant rules, decisions, tests and implementation paths after that.

For RETRY, inspect the failure and continue repairs with the same --run ID.
Terminal decisions remain closed. For interrupted rounds inspect partial logs and
disclose the interruption before choosing a new ID. Include the run ID and next
action in handoff. Optionally pass --next-action with a short nonsensitive note.
