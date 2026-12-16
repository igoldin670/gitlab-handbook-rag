#!/usr/bin/env bash
# Download the GitLab handbook pages this project uses into data/.
set -euo pipefail
cd "$(dirname "$0")"

# Pinned so test answers keep matching the text they were written against.
COMMIT=28684d03547a1cf2b8ee62405e9eccd29e729ce3
URL=https://gitlab.com/gitlab-com/content-sites/handbook.git

git init -q data
git -C data remote get-url origin >/dev/null 2>&1 || git -C data remote add origin "$URL"
git -C data sparse-checkout set --no-cone \
  /LICENSE \
  /content/handbook/total-rewards/ \
  /content/handbook/people-group/time-off-and-absence/
git -C data fetch -q --depth 1 --filter=blob:none origin "$COMMIT"
git -C data checkout -q --detach "$COMMIT"

echo "$(find data/content -name '*.md' | wc -l) pages in data/ at ${COMMIT:0:8}"
