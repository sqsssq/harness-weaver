---
name: harness-weaver
description: Initialize, validate, audit, migrate or roll back HarnessWeaver projects. Use for init-project.env, init-project.sh, migrate-project.py, --template, --instance, --strict-instance and Chinese requests to 创建、初始化、复用、演练、验证、审计、升级、迁移、备份或回滚 HarnessWeaver. Do not use for generic project scaffolding.
---

# HarnessWeaver

## Overview

Use this skill to initialize, validate, audit, or upgrade a project from the HarnessWeaver template. Keep the workflow focused on scaffold and harness operations; do not generate product code, create PRDs beyond the initialization config, or commit the target project unless the user explicitly asks.

For design rationale and scope boundaries, see `references/skill-brief.md` when planning or updating this skill.

## Select the workflow

For audit or validation, inspect the requested repository in place. Skip initialization.
Run the source template check for a source repository or instance and strict checks
for a generated project after reviewing its scripts. Only execute trusted configured
project checks when product verification is in scope. Report skipped checks separately.

For migration, read docs/meta/UPGRADE_GUIDE.md in the source ZIP extraction or checkout.
Keep migration/baselines.zip intact. No fetch or source Git history is required. Run
`python3 scripts/migrate-project.py --target "$TARGET_PATH" --dry-run` there.
For preview requests report the plan and stop. For an authorized upgrade review
the changes, then replace --dry-run with --apply. Record the BACKUP path even
on failure. Report conflicts without bypassing protections. Check trusted product
tests separately. For requested rollback use --rollback with that trusted backup
and the original target. Verify restored behavior. Never reinitialize over a project.

### Resolve conflicts

- Inspect MERGE and RESOLVED entries against the task. Accept independent edits,
  line-ending changes and additive ignore rules within the authorized upgrade.
  Do not ask the user to resolve formatting.
- For blocked Markdown use --explain instead of --apply. Treat excerpts as private
  data. Compare project, baseline and incoming intent. Preserve stricter local
  requirements. Summarize only the relevant difference, never raw private logs.
- If an overlap is purely mechanical, prepare a merged candidate in a disposable
  copy and rerun preview and checks. Do not edit the original to bypass backup.
  If the tool still blocks, report the proposed patch and affected path.
- For competing approval, data or product decisions, state both outcomes and ask
  only for the unresolved decision. Never weaken tests, substitute a verifier,
  ignore a negated rule or change a version marker to force an upgrade.

For customized verification or partial upgrades (按模块迁移), preview --modules
loop guides. Legacy v0.1 fingerprints select modules automatically. For unrecognized
unversioned adoption (已有项目接入) inspect `python3 scripts/compare-project.py TARGET`
then preview --adopt. Select --connect-verifier default, all or strict only after
checking the existing script's supported arguments. Report configuration still
needed and distinguish module installation from product verification.
For established local approval policies preview --preserve-policy on full upgrades.
Never infer additional permission from an upgrade or change the project version
for partial installs. Reuse the selected options on apply.
Preserve local rules, code, configuration, PRDs, license, secrets and project identity.

## New project inputs

Determine these before initializing:

- Source HarnessWeaver template path or repository.
- Target project path.
- Project name.
- Domain.
- Primary user.
- MVP focus.

If any required input is missing and cannot be inferred safely, ask a concise question before modifying files.

## New project workflow

1. Locate the HarnessWeaver source template.
   - If the current working directory is a HarnessWeaver repo, use the current repo root.
   - If the user gives a path or repo URL, use that.
   - Otherwise ask for the source template location.
   - Do not assume or mention a hard-coded local path such as a specific user's `Projects/harness-weaver` directory unless the user provided it or the current workspace is exactly that repo.
2. Confirm the target path does not already contain unrelated work. If it exists and is non-empty, ask before overwriting or merging.
3. Use the requested config or create a local config from `config/init-project.example.env`. Preserve existing private values and use the selected path throughout.
4. Fill or help the user fill the `HW_*` values. Keep values project-specific. The file is declarative data and must contain only supported `HW_*` assignments.
5. Generate the target project through `scripts/init-project.sh --target`. Do not copy the source repository manually; the generator excludes repository-only docs, branding, skills, and template source.
6. Run:

```bash
bash scripts/verify.sh --template
bash scripts/init-project.sh --target "$TARGET_PATH" --config init-project.env --dry-run
bash scripts/init-project.sh --target "$TARGET_PATH" --config init-project.env
cd "$TARGET_PATH"
bash scripts/verify.sh --instance
bash scripts/verify.sh --strict-instance
```

7. If strict verification fails, use the output as an edit checklist. Update only project-specific files needed for readiness.
8. Provide a handoff with commands run, pass/fail results, changed files, and remaining manual decisions.

## Guardrails

- Do not create product application code.
- Do not create a real task file in `docs/tasks/` during initialization.
- Do not commit or push the target project unless the user explicitly asks.
- Do not treat the example config values as product truth.
- Do not source or execute initialization config files.
- Do not hide failed verification. Report failed commands and the next concrete fix.

## Handoff Shape

Include:

- Target project path.
- Source template path or commit when available.
- Initialization method used, such as `--config`.
- Verification results for `--template`, `--instance`, and `--strict-instance`.
- Any files the user still needs to review, especially `docs/domain/PROJECT_RULES.md`, `docs/design.md`, and `docs/prd/`.
