# AGENTS.md

HarnessWeaver is a reusable Codex harness engineering template and optional skill for initializing PRD-first, task-based AI-assisted development projects.

This repository develops the HarnessWeaver template itself. Do not treat the root `AGENTS.md` as the file copied into generated projects. The generated-project version lives at `templates/project/AGENTS.md`.

## Project Context

- Project name: `HarnessWeaver`
- Domain: reusable Codex harness engineering templates
- Primary user: project creators who want PRD-first, task-based AI-assisted development
- Current focus: clean generation, bounded agent execution, verification evidence and optional skill support
- Explicit non-goals: choosing an application stack, generating product code by default, or replacing project-specific human review

## Repository Map

```text
AGENTS.md                 HarnessWeaver repo maintenance rules
templates/project/        generated-project scaffold
config/                   initialization config examples
docs/meta/                reusable Codex workflow
docs/harness/             harness maturity, sensors, and failure patterns
docs/domain/              project-specific guardrail template
docs/design.md            project-specific design standards template
docs/prd/                 product direction and MVP boundary templates
docs/tasks/               task workflow templates
scripts/                  verification and initialization entry points
skills/                   optional Codex skills for HarnessWeaver workflows
```

## Working Agreements

- Keep generated-project template files generic and placeholder-driven.
- Keep HarnessWeaver repo maintenance rules in this root `AGENTS.md`.
- Keep generated-project rules and files in `templates/project/`.
- Do not add real project task files to `docs/tasks/`; keep only reusable task workflow templates.
- Do not add product application code to this repository.
- Run `bash scripts/verify.sh --template` before handoff.
- Test reuse via the generator in a temporary directory. Exercise both success and failure paths for changed behavior.
- Check existing changes first. Preserve unrelated work and local configuration. Never publish run logs or user data.
- Update both version files together and record user-visible changes in the changelog.
- Keep generated instructions in sync with their referenced guides. Check product behavior in generated projects, not via the source structure check alone.
- Commit and push only after the relevant verification passes and the user has approved or requested it.

## Before Template Changes

Before changing the template, read:

1. `README.md`
2. `docs/domain/PROJECT_RULES.md`
3. Relevant files under `docs/harness/`
4. Relevant files under `docs/meta/`
5. `templates/project/AGENTS.md` when generated-project behavior is affected
6. `skills/harness-weaver/SKILL.md` when skill behavior is affected

## Verification

Prefer:

```bash
bash scripts/verify.sh --template
```

For initialization or generated-project changes, run the temporary-project regression suite:

```bash
bash scripts/test-template.sh
```

Do not claim verification passed unless it actually ran.
