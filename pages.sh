#!/bin/bash
# GitHub Pages helper for the Deployment desk. Needs `gh auth status` = logged in. Site files live in ~/roe/site/.
#   bash pages.sh init [REPO]  -> create public repo REPO (default roe-site), push site/, enable Pages, print URL -> pages_url.txt
#   bash pages.sh push ["msg"] -> commit + push site/, then wait until GitHub Pages has built THIS commit (up to ~3 min)
#   bash pages.sh status       -> latest Pages build
# Do `init` BEFORE the exam (Pages' first build takes 1-2 min). One site for the whole exam: the desk locks the URL.
set -e; cd "$(dirname "$0")"; mkdir -p site
OWNER=$(gh api user --jq .login)
repo(){ cat .pages_repo 2>/dev/null || echo roe-site; }
case "${1:-status}" in
init)
  R=${2:-roe-site}; echo "$R" > .pages_repo
  [ -f site/index.html ] || printf '<!doctype html>\n<html lang="en"><head><meta charset="utf-8"><title>ROE site</title></head><body><h1>ROE site</h1></body></html>\n' > site/index.html
  touch site/.nojekyll
  cd site; [ -d .git ] || { git init -q -b main; }
  git config user.name >/dev/null || git config user.name "$OWNER"
  git config user.email >/dev/null || git config user.email "$(gh api user --jq '(.id|tostring)+"+"+.login')@users.noreply.github.com"
  git add -A; git commit -qm "init" || true
  gh repo view "$OWNER/$R" >/dev/null 2>&1 || gh repo create "$OWNER/$R" --public -d "TDS ROE deployment desk site" >/dev/null
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$OWNER/$R.git"
  gh auth setup-git >/dev/null 2>&1 || true
  git push -q -u origin main
  gh api -X POST "repos/$OWNER/$R/pages" -f build_type=legacy -f 'source[branch]=main' -f 'source[path]=/' >/dev/null 2>&1 || true
  U="https://$OWNER.github.io/$R/"; echo "$U" > ../pages_url.txt; echo "PAGES URL: $U  (first build 1-2 min)";;
push)
  cd site; git add -A; git commit -qm "${2:-update $(date +%T)}" || echo "(nothing new to commit)"
  git push -q; SHA=$(git rev-parse HEAD); R=$(cd .. && repo)
  for i in $(seq 1 36); do
    b=$(gh api "repos/$OWNER/$R/pages/builds/latest" --jq '.status+" "+.commit' 2>/dev/null || echo "none -")
    case "$b" in "built $SHA") echo "Pages built $SHA"; exit 0;; errored*) echo "BUILD ERROR: $b"; exit 1;; esac
    python3 -c "import time;time.sleep(5)"
  done; echo "still building ($b); run desk watch anyway (unpublished checks are free)";;
status) R=$(repo); gh api "repos/$OWNER/$R/pages/builds/latest" --jq '{status,commit,error:.error.message}'; cat pages_url.txt 2>/dev/null;;
esac
