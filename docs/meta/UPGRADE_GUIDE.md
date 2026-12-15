# Upgrade Guide

Use this guide when an existing project based on HarnessWeaver wants to absorb newer template improvements.

## Principles

- Do not blindly overwrite project-specific PRD, domain, design, task, or decision files.
- Prefer copying reusable workflow and harness improvements first.
- Preserve local product decisions unless the project owner explicitly asks to update them.
- Run verification before and after the upgrade.

## Automatic migration

Use an extracted source ZIP or checkout with Git installed, Python 3.9+ and
macOS or Linux. Keep migration/baselines.zip inside the source directory.
Work on an idle target outside this directory.
Keep an independent backup of application data. Preview is read-only.

```bash
python3 scripts/migrate-project.py --target "../my project" --dry-run
python3 scripts/migrate-project.py --target "../my project" --apply
# To undo, use the exact private JSON path printed after BACKUP.
python3 scripts/migrate-project.py --target "../my project" --rollback "$BACKUP"
```

The version marker selects a bundled baseline from v0.2.0 onward. Local Git
performs three-way merges without a repository or network. Before full migration,
review changes to authorization. Add --preserve-policy to keep AGENTS.md and
the commit guide intact. Review new workflow instructions separately in that case.
This option grants no new permission.
Project README files, PRDs, domain rules, tasks, licenses and application data
remain project-owned. Review them separately for outdated text. Existing project
checks remain configured. RESOLVED marks independent Markdown edits and additive
ignore rules. Literal exceptions like !.env.example are preserved. Ambiguous
negations, conflicting edits and custom verification scripts
and unsafe paths require review. Replace --dry-run with --explain to inspect
private Markdown conflicts locally. A blocked preview exits nonzero without writes.
Do not publish excerpts containing private project text.

Maintainers rebuild the bundle from a full clone using
`python3 scripts/build-baselines.py`. CI compares it against Git using --check.

Apply saves only affected files and permissions in a private sibling directory.
Keep the printed path and protect its contents. The checksum detects accidental
corruption. Only use backups you trust. No Git commit or push occurs in the target.
Strict structure verification runs on apply. A failed check triggers restoration.
Run trusted product tests separately. After an interruption use rollback with the
same target and backup. Later changes to affected files block rollback. Save those
edits separately and reconcile before retrying. Keep historical backups until
product acceptance. Old run reports may lack comparable workspace fingerprints.

## Selective migration and adoption

Keep .harnessweaver-manifest.json with the project. It records scaffold and module
versions, policy handling, verification ownership and the last operation. Later
upgrades use module-specific baselines. Rollback restores the prior manifest.

Both original v0.1.0 initialization files must match the bundled fingerprints for
automatic legacy detection. Such projects default to all modules. Unrecognized
unversioned projects need --adopt. Unknown explicit versions require manual review.

```bash
python3 scripts/migrate-project.py --target ../legacy --modules loop guides --connect-verifier all --dry-run
python3 scripts/migrate-project.py --target ../existing --adopt --modules guides --dry-run
```

Use tasks for the Markdown scheduler, specification history and review tools.
Upgrade tasks and loop together for risk-based approval. Older reports lack
evidence hashes and require a fresh run. Include loop for task-bound
verification. Use loop for the runner, local log ignore rule and check configuration. Use guides
for context and iteration documentation. Review the preview before replacing
--dry-run with --apply. Module installs preserve the version marker, policy,
product files and verification script. They verify installation only. Rollback
uses the same backup command and removes only newly created empty directories.

For a new configuration, --connect-verifier accepts default (no argument), all
(--all) or strict (--strict-instance). Inspect the existing script and select a
supported command. This adds an L3 check to run later, never during installation.
Existing configurations stay untouched. Without a connection, add trusted checks
before use. New module configs explicitly skip the scaffold gate. Review skipped
checks and run `python3 scripts/agent-loop.py` separately for product validation.

## Recommended Upgrade Flow

From the source run `python3 scripts/compare-project.py TARGET`. REVIEW includes
expected project substitutions. MISSING does not imply a file should be copied.
Resolve conflicts manually. Preserve existing licenses, user content and custom tooling.
For older projects merge the context guide, loop runner, config, verification scripts
and ignore rules together. Confirm the target passes verification before recording
the new version.

1. Review `CHANGELOG.md` in the source HarnessWeaver template.
2. Identify reusable files that changed, such as:
   - `scripts/verify.sh`
   - `scripts/init-project.sh`
   - `templates/project/AGENTS.md`
   - `docs/meta/`
   - `docs/harness/`
   - `config/init-project.example.env`
3. Identify project-specific files that need manual merge, such as:
   - root `AGENTS.md`
   - generated-project root `AGENTS.md`
   - `docs/domain/PROJECT_RULES.md`
   - `docs/design.md`
   - `docs/prd/`
   - `docs/tasks/`
4. Copy or merge the reusable changes.
5. Run:

```bash
bash scripts/verify.sh --instance
bash scripts/verify.sh --strict-instance
```

6. Record any project-specific upgrade decision in `docs/prd/09-decision-log.md`.

## Common Upgrade Cases

### Add the v0.3.0 loop

Merge the source verifier and the generated scaffold's scripts/agent-loop.py,
config/harness.json, loop guide, task workflow and AGENTS instructions together.
Ignore /.harness/runs/ in Git. Preserve local checks and configure trusted commands
before running project verification. Update the scaffold version after verification.

### Add Config-Based Initialization

Copy:

- `config/init-project.example.env`
- updated `scripts/init-project.sh`
- updated `.gitignore`

Then decide whether the existing project needs a local `init-project.env`. Do not commit local initialization files unless the project intentionally treats them as public examples.

### Add Design Standards

Copy `docs/design.md` only if the existing project does not already have a design standard file. If it does, merge the HarnessWeaver structure into the existing file instead of replacing it.

### Add Strict Readiness Guidance

Copy `docs/harness/06-strict-readiness.md` and update `scripts/verify.sh` if the project wants strict readiness checks.

## Verification Notes

- `--instance` confirms no unresolved template placeholder tokens remain.
- `--strict-instance` also rejects setup TODO markers.
- If strict verification fails because existing project notes intentionally mention setup markers, reword those notes or document why strict readiness is not yet required.
