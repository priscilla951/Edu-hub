#!/data/data/com.termux/files/usr/bin/bash
set -e
msg="${1:-Update Edu-hub files}"
git add -A
if git diff --cached --quiet; then
  echo "No changes to push."
  exit 0
fi
git commit -m "$msg"
git push
