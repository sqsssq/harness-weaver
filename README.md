<div align="center">
  
![HarnessWeaver workflow hero](docs/assets/harnessweaver-hero.png)
  
# HarnessWeaver

🇺🇸 English | [🇨🇳 简体中文](README.zh-CN.md)



**Bootstrap a structured harness for AI-assisted development.**

Reusable Codex harness engineering template for PRD-first, task-based AI-assisted development.

</div>

It helps new projects start with a stable `AGENTS.md` entry point, PRD-first planning, small implementation tasks, verification before handoff, human review before commit, harness maturity stages, and project-specific guardrails.

HarnessWeaver is not an application framework. It does not choose your frontend stack, backend, database, deployment model, or AI provider. It gives Codex and humans a reusable operating system for making those choices deliberately.

## What You Get

- A reusable `AGENTS.md` workflow for Codex-assisted projects.
- PRD, task, verification, handoff, and commit guides.
- Config-based initialization for new project instances.
- Template, instance, and strict-instance verification modes.
- Harness maturity stages from framework checks to continuous checks.
- Optional local Codex skill for HarnessWeaver initialization and validation.

## Who Is This For?

HarnessWeaver is designed for developers, researchers, and builders who use AI coding agents such as Codex and want a repeatable project workflow based on PRDs, small tasks, verification, and human review.

## Recommended Use Cases

HarnessWeaver is suitable for:

- AI-assisted software prototypes.
- Research software projects.
- Education technology demos.
- Product MVPs.
- Existing repositories that need a PRD-first Codex workflow.

It is less suitable for:

- One-off scripts.
- Tiny repositories that do not need PRD or task tracking.
- Projects that already have a mature engineering process.

## Quick Start

```bash
cp config/init-project.example.env init-project.env
# Edit init-project.env, then choose an empty target path.
bash scripts/init-project.sh --target ../my-project --config init-project.env --dry-run
bash scripts/init-project.sh --target ../my-project --config init-project.env
cd ../my-project
bash scripts/verify.sh --instance
bash scripts/verify.sh --strict-instance
```

## Agent Loop

For medium and high risk tasks, attach a review decision to the latest verification
packet. High risk requires a different reviewer and archived requirements.
See [review by risk](templates/project/docs/tasks/ENGINE.md#review-by-risk).

Preview a requirement delta with `python3 scripts/specs.py preview proposal.json`.
Use `analyze` to find missing task links or required checks before implementation.

In a generated project, [opt tasks into scheduling](templates/project/docs/tasks/ENGINE.md).
Run `python3 scripts/tasks.py next` to find unblocked work, then
`python3 scripts/agent-loop.py --task EXPORT --run export-01` with your IDs.
The [verification guide](templates/project/docs/meta/ITERATION_LOOP_GUIDE.md)
describes required checks and JUnit progress tracking. Recommendations never start work automatically.

See [engineering references](docs/harness/REFERENCES.md) for the design sources and scope.

For customized projects preview `python3 scripts/migrate-project.py --target ../my-project --modules loop guides`.
Use `--adopt` for unversioned projects or `--preserve-policy` for full upgrades
that should retain local agent and commit rules. See the [module guide](docs/meta/UPGRADE_GUIDE.md#selective-migration-and-adoption).

Upgrading an existing project? Preview with `python3 scripts/migrate-project.py --target ../my-project --dry-run`
from an extracted source ZIP or checkout. Keep `migration/baselines.zip` intact.
Git is needed for local merges only. No history or network is required.
Use `--explain` for private conflict details. See the [backup and rollback guide](docs/meta/UPGRADE_GUIDE.md).

After initialization, configure trusted test commands in `config/harness.json` in the generated project.
Use `bash scripts/verify.sh --project` for CI or `python3 scripts/agent-loop.py --run fix-01`
after each agent edit with the same run ID. Python 3.9+ on macOS or Linux is required for these checks.
Empty checks block product sign-off. See the [loop guide](templates/project/docs/meta/ITERATION_LOOP_GUIDE.md).

## Recovery and review

In a generated project use Python 3.9+ on macOS or Linux. Keep the run ID across repairs.
Inspect a checkpoint with `python3 scripts/agent-loop.py --resume fix-01` and list
recurring failures with `python3 scripts/agent-loop.py --retrospective`.
Resume is read-only. Compare files manually outside Git roots. Named rounds block on
detected workspace changes. Write artifacts to HW_EVIDENCE_DIR and keep logs private.
Use the interpreter required by your project tests.

## How To Use

1. Clone or download HarnessWeaver.
2. Run template verification:

```bash
bash scripts/verify.sh --template
```

3. Create and edit a local initialization config:

```bash
cp config/init-project.example.env init-project.env
# Edit init-project.env, then run from HarnessWeaver:
bash scripts/init-project.sh --target ../my-project --config init-project.env --dry-run
bash scripts/init-project.sh --target ../my-project --config init-project.env
```

You can also pass the core fields directly:

```bash
bash scripts/init-project.sh \
  --target ../my-project \
  --project-name "My Project" \
  --domain "local productivity tool" \
  --primary-user "solo operators" \
  --mvp-focus "capture and review daily notes"
```

4. Enter the generated project and run instance verification:

```bash
cd ../my-project
bash scripts/verify.sh --instance
```

5. Edit any remaining readiness values, then run strict instance verification before task execution:

```bash
bash scripts/verify.sh --strict-instance
```

For the recommended editing order, see `docs/harness/06-strict-readiness.md`.
For project-specific UI and experience standards, fill in `docs/design.md` before product UI work.

## Template Principle

Keep generic workflow separate from project-specific rules.

- `AGENTS.md`: HarnessWeaver repository maintenance rules.
- `templates/project/`: clean generated-project scaffold.
- `docs/meta/`: reusable Codex workflow.
- `docs/harness/`: reusable harness engineering structure.
- `docs/domain/`: project-specific guardrails.
- `docs/design.md`: project-specific design standards.
- `docs/prd/`: project-specific product direction.
- `config/`: reusable initialization config examples.

Template changes are tracked in `CHANGELOG.md`. Existing projects can use `docs/meta/UPGRADE_GUIDE.md` when pulling newer HarnessWeaver improvements forward.
The current template version is stored in `VERSION`; generated projects record their source version in `.harnessweaver-version`.

## Optional Codex Skill

This repository includes an optional Codex skill at `skills/harness-weaver/`. Codex discovers the same skill inside this repository through `.agents/skills/harness-weaver`. Generated projects do not include the skill unless it is installed separately.

## Verification Modes

HarnessWeaver separates template verification from instance verification:

- `bash scripts/verify.sh --template` allows placeholder tokens like `{PROJECT_NAME}`.
- `bash scripts/verify.sh --instance` fails if placeholder tokens remain.
- `bash scripts/verify.sh --strict-instance` fails if placeholder tokens or unresolved TODO markers remain.

All modes check required files, source-project-specific leakage, executable scripts, and Markdown path references.

Run `bash scripts/test-template.sh` to exercise a full temporary initialization, instance verification, strict verification, and safe-config regression test.

## Harness Stages

HarnessWeaver uses staged gates so a project can start before product development and grow its harness over time:

- Stage 0: Framework Harness. Complete before product code exists.
- Stage 1: Fixture or Schema Harness. Trigger when structured content, data, or workflow fixtures appear.
- Stage 2: Logic Harness. Trigger when paths, states, rules, or outcomes can be simulated.
- Stage 3: Product UI Harness. Trigger when user-facing UI exists.
- Stage 4: Continuous Harness. Trigger when project tooling and CI can run stable checks.

Detailed stage gates live in:

- `docs/harness/stages/stage-0-framework.md`
- `docs/harness/stages/stage-1-fixture-schema.md`
- `docs/harness/stages/stage-2-logic.md`
- `docs/harness/stages/stage-3-product-ui.md`
- `docs/harness/stages/stage-4-continuous.md`
