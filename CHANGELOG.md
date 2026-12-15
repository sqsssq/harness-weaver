# Changelog

All notable HarnessWeaver template changes should be recorded here.

This project follows semantic versioning. Keep new work under `Unreleased` until the next release is cut.

## Unreleased

- No unreleased changes yet.

## v1.6.0 - 2026-12-15

- Add risk-based review packets, independent findings and requirement-level evidence gates.

## v1.5.0 - 2026-12-15

- Add versioned requirement deltas, read-only coverage analysis and change history.

## v1.4.0 - 2026-12-15

- Add dependency-aware Markdown task scheduling, status transitions and task-bound verification.

## v1.3.0 - 2026-12-15

- Add required and optional acceptance checks, JUnit evidence and case-level progress detection.

## v1.2.1 - 2026-12-15

- Record module versions and migration state with rollback support.

## v1.2.0 - 2026-12-15

- Detect legacy scaffolds and support policy-preserving upgrades, selective modules and adoption with existing verification.

## v1.1.0 - 2026-12-15

- Bundle offline migration baselines and resolve independent documentation and ignore-file edits with conflict reporting.

## v1.0.0 - 2026-12-15

- Stable migration and recovery workflow for versioned projects. See docs/meta/UPGRADE_GUIDE.md.

## v1.0.0-rc.3 - 2026-12-15

- Integrated migration and rollback with the bilingual skill and expanded historical tests.

## v1.0.0-rc.2 - 2026-12-15

- Added version-aware migration previews, three-way merges, private backups and guarded rollback.

## v1.0.0-rc.1 - 2026-12-15

- Separate task status from acceptance changes and generate product-specific criteria.

## Pre-release snapshot (marked 1.0.0) - 2026-12-15

- Established the generated project workflow and recorded release scope and compatibility in docs/harness/evaluation.md.

## v0.9.0 - 2026-12-15

- Detect workspace drift during named rounds and document compatibility and recovery in both languages.

## v0.8.0 - 2026-12-15

- Recorded three real-library integration checks against direct execution.

## v0.7.0 - 2026-12-15

- Added a read-only adoption and upgrade comparison and separate skill workflows.

## v0.6.0 - 2026-12-15

- Run template regressions on Linux and macOS for pushes and pull requests.

## v0.5.0 - 2026-12-15

- Added local recurring failure analysis and a human-reviewed regression workflow.

## v0.4.0 - 2026-12-15

- Added per-round checkpoints and read-only resume with Git workspace comparison.

## v0.3.1 - 2026-12-15

- Aligned agent instructions, verification evidence and commit criteria.

## v0.3.0 - 2026-12-15

- Added bounded agent repair rounds with local reports, per-check logs and human review.
- Added opt-in project verification with configurable commands, timeouts and evidence requirements.
- Kept initialization and structural checks independent of Python and application tooling.

## v0.2.0 - 2026-09-02

### Added

- Clean generated-project scaffold under `templates/project/`.
- Machine-readable source `VERSION` and generated `.harnessweaver-version` files.
- Repository-local Skill discovery through `.agents/skills/harness-weaver`.
- End-to-end template regression tests in `scripts/test-template.sh`.

### Changed

- `scripts/init-project.sh` now generates an empty target through `--target` instead of customizing a copied source repository.
- Generated projects receive project-specific README files and exclude HarnessWeaver branding, skills, and template source.
- `scripts/verify.sh` now detects template versus instance structure and scans text files only.
- README, harness guidance, upgrade guidance, and the HarnessWeaver Skill now use the clean generation flow.

### Security

- Initialization config files are parsed as declarative, allowlisted `HW_*` values and are no longer executed as shell code.

## v0.1.0 - 2026-07-02

Initial HarnessWeaver template.

### Added

- Config-based initialization via `config/init-project.example.env` and `scripts/init-project.sh --config`.
- Initialization preview via `scripts/init-project.sh --dry-run`.
- Project-specific design standards entry point at `docs/design.md`.
- Strict instance readiness guide at `docs/harness/06-strict-readiness.md`.
- Local initialization config ignore rule for `init-project.env`.
- Optional Codex skill scaffold at `skills/harness-weaver/` for HarnessWeaver project initialization.
- Repository identity cleanup with root `AGENTS.md` for HarnessWeaver itself and generated-project `AGENTS.md` at `templates/base/AGENTS.md`.
- MIT license.
- Recommended use cases in README.

### Changed

- Optional Codex skill renamed from `harnessweaver-init` to `harness-weaver`.
- `scripts/verify.sh` now requires the initialization config example, design standards, strict readiness guide, and `.gitignore`.
- Strict instance verification now prints a grouped TODO summary when readiness markers remain.
- Product summary wording was adjusted to avoid duplicated "is" text after initialization.

## Versioning Notes

- Use `MAJOR` for incompatible template structure or workflow changes.
- Use `MINOR` for new reusable template capabilities.
- Use `PATCH` for fixes, wording improvements, and verification refinements.
