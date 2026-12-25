#!/usr/bin/env bash

set -euo pipefail

release_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$release_root"

python3 -m json.tool .claude-plugin/marketplace.json >/dev/null
python3 -m json.tool skills.sh.json >/dev/null

if command -v agentskills >/dev/null 2>&1; then
  skill_validator=(agentskills)
elif command -v uvx >/dev/null 2>&1; then
  skill_validator=(uvx --from skills-ref==0.1.1 agentskills)
else
  echo "Install skills-ref 0.1.1 or uv before validating the Agent Skills schema." >&2
  exit 1
fi

# The Agent Skills schema rejects Claude Code's frontmatter extensions, so
# validate a copy with only those keys removed; every other field stays strict.
claude_code_fields='^(argument-hint|disable-model-invocation):'
schema_tmp="$(mktemp -d)"
trap 'rm -rf "$schema_tmp"' EXIT
for skill_dir in skills/*; do
  skill_name="$(basename "$skill_dir")"
  cp -R "$skill_dir" "$schema_tmp/$skill_name"
  awk -v drop="$claude_code_fields" '
    NR == 1 && /^---$/ { in_fm = 1; print; next }
    in_fm && /^---$/ { in_fm = 0; print; next }
    in_fm && $0 ~ drop { next }
    { print }
  ' "$skill_dir/SKILL.md" >"$schema_tmp/$skill_name/SKILL.md"
  "${skill_validator[@]}" validate "$schema_tmp/$skill_name"
done

skills_output="$(npx --yes skills@1.5.23 add . --agent codex --list 2>&1)"
printf '%s\n' "$skills_output"
# CI may insert ANSI color codes between "Found" and the count.
skills_output="$(printf '%s\n' "$skills_output" | python3 -c 'import re, sys; print(re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", sys.stdin.read()))')"
grep -Fq "Found 11 skills" <<<"$skills_output"

for skill_name in \
  remote-training-monitor \
  remote-job-preflight \
  remote-job-watchdog \
  remote-job-phase-gate \
  remote-job-watch-and-fix \
  adhd-thinking-partner \
  ooh-whats-that \
  come-at-me \
  am-i-making-this-up \
  what-did-i-build \
  why-tho; do
  grep -Fq "$skill_name" <<<"$skills_output"
done

python3 -m unittest discover -s tests

npx --yes @anthropic-ai/claude-code@2.1.237 plugin validate --strict .
git diff --check

printf '%s\n' "Release validation passed."
