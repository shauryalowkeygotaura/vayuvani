#!/usr/bin/env bash
# Add new days to the chimney-archive branch. Run from the repo root by chimney-archive.yml.
set -euo pipefail
branch=chimney-archive
work=$(mktemp -d)/archive
git worktree add -q --detach "$work"
# ls-remote exits 2 only when the branch is missing: a network error must not start an empty archive.
code=0; git ls-remote --exit-code --heads origin "$branch" >/dev/null || code=$?
case $code in
  0) git -C "$work" fetch -q --depth=1 origin "$branch" && git -C "$work" checkout -q --detach FETCH_HEAD ;;
  2) git -C "$work" checkout -q --orphan "$branch" && git -C "$work" rm -rfq . ;;
  *) exit "$code" ;;
esac
python -m attribution.ingest.stack_archive .kaun_state/stacks.json "$work/chimneys"
git -C "$work" add -A
if git -C "$work" diff --cached --quiet; then echo "nothing new"; exit 0; fi
git -C "$work" -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit -q -m "Chimney readings to $(date -u +%F)"
git -C "$work" push -q origin "HEAD:refs/heads/$branch"
