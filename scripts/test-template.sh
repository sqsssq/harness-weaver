#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
temp_root="$(mktemp -d /tmp/harness-weaver-test.XXXXXX)"

cleanup() {
  local status="$?"
  trap - EXIT
  find "$temp_root" -depth -delete
  exit "$status"
}
trap cleanup EXIT

target="$temp_root/generated-project"
dry_target="$temp_root/dry-run-project"
bad_target="$temp_root/bad-project"
literal_target="$temp_root/literal-project"
bad_config="$temp_root/bad.env"
literal_config="$temp_root/literal.env"
marker="$temp_root/config-was-executed"

bash "$repo_root/scripts/verify.sh" --template

bash "$repo_root/scripts/init-project.sh" \
  --target "$dry_target" \
  --config "$repo_root/config/init-project.example.env" \
  --dry-run

if [[ -e "$dry_target" ]]; then
  echo "Dry run unexpectedly created a target directory."
  exit 1
fi

bash "$repo_root/scripts/init-project.sh" \
  --target "$target" \
  --config "$repo_root/config/init-project.example.env"

(
  cd "$target"
  bash scripts/verify.sh
  bash scripts/verify.sh --instance
  bash scripts/verify.sh --strict-instance
  python3 -c 'import json, pathlib; m=json.load(open(".harnessweaver-manifest.json")); assert set(m["modules"].values()) == {m["scaffold_version"]} == {pathlib.Path(".harnessweaver-version").read_text().strip()}'
  grep -Fq 'docs/meta/ITERATION_LOOP_GUIDE.md' AGENTS.md
  grep -Fq '## Verification Integrity' AGENTS.md
  grep -Fq '## Definition of Done' AGENTS.md
  grep -Fq '.harnessweaver-version' CHANGELOG.md
  grep -Fq 'capture and review daily notes' docs/prd/06-acceptance-criteria.md
  if grep -Eq 'Replace this placeholder content|Framework Acceptance Criteria' docs/domain/PROJECT_RULES.md docs/prd/06-acceptance-criteria.md; then
    exit 1
  fi
  bash scripts/init-project.sh --config config/init-project.example.env --dry-run
)

if [[ -e "$target/templates" || -e "$target/skills" || -e "$target/docs/assets" ]]; then
  echo "Generated project contains source-only template, skill, or branding files."
  exit 1
fi

if ! grep -q '^# My Project$' "$target/README.md"; then
  echo "Generated README does not use the project name."
  exit 1
fi

if ! cmp -s "$repo_root/VERSION" "$target/.harnessweaver-version"; then
  echo "Generated project version does not match the template version."
  exit 1
fi

printf '%s\n' \
  'HW_PROJECT_NAME="Unsafe Project"' \
  'HW_DOMAIN="security test"' \
  'HW_PRIMARY_USER="template maintainers"' \
  'HW_MVP_FOCUS="reject executable config"' \
  "touch \"$marker\"" > "$bad_config"

if bash "$repo_root/scripts/init-project.sh" --target "$bad_target" --config "$bad_config"; then
  echo "Executable config content was accepted."
  exit 1
fi

if [[ -e "$marker" || -e "$bad_target" ]]; then
  echo "Invalid config content changed the filesystem."
  exit 1
fi

printf 'HW_PROJECT_NAME="$(touch %s)"\n' "$marker" > "$literal_config"
printf '%s\n' \
  'HW_DOMAIN="security test"' \
  'HW_PRIMARY_USER="template maintainers"' \
  'HW_MVP_FOCUS="treat config values as data"' >> "$literal_config"

bash "$repo_root/scripts/init-project.sh" --target "$literal_target" --config "$literal_config"
if [[ -e "$marker" ]]; then
  echo "Command substitution inside a config value was executed."
  exit 1
fi

python3 "$repo_root/scripts/compare-project.py" "$target" > "$temp_root/comparison"
grep -qx 'REVIEW AGENTS.md' "$temp_root/comparison"
grep -qx 'SAME scripts/agent-loop.py' "$temp_root/comparison"
python3 "$repo_root/scripts/test-tasks.py" "$target"
python3 "$repo_root/scripts/test-loop.py" "$target"
echo "HarnessWeaver template regression tests passed."
