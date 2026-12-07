#!/bin/sh
# Installs the privacy checks into this computer's .git/hooks (they aren't uploaded by git).
# Run from the project folder:  sh tools/install_git_hooks.sh
set -e
cd "$(dirname "$0")/.."
hooks="$(git rev-parse --git-dir)/hooks"
cp tools/git-hooks/pre-commit tools/git-hooks/pre-push "$hooks/"
chmod +x "$hooks/pre-commit" "$hooks/pre-push"
if [ ! -s "$hooks/personal_patterns" ]; then
  printf '%s\n' 'gmail\.com' '/Users/[a-z]' > "$hooks/personal_patterns"
  echo "Created $hooks/personal_patterns. Add your own name, personal and school emails (one per line)."
fi
git config user.name "wfischer29-ui"
git config user.email "262215077+wfischer29-ui@users.noreply.github.com"
echo "Privacy checks installed; commits will use the GitHub noreply address."
