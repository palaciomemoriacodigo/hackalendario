#!/usr/bin/env bash
# Commit the JSON files under data/ to the `data` branch.
#
# `main` is protected and only changes through reviewed pull requests, so the daily
# catalog lives on its own branch. The commit is built without switching branches or
# touching the working tree, and only JSON data files are ever included.
#
# Needs: GH_TOKEN (a token allowed to push to the repository) and GITHUB_REPOSITORY.
# PUBLISH_REMOTE overrides the remote, for testing against a local repository.
set -euo pipefail

branch="data"
remote="${PUBLISH_REMOTE:-https://github.com/${GITHUB_REPOSITORY}.git}"

git_remote() {
  if [ -n "${PUBLISH_REMOTE:-}" ]; then
    git "$@"
  else
    # Pass the token in a header so it never appears in a URL or in the git config.
    local auth
    auth=$(printf 'x-access-token:%s' "${GH_TOKEN}" | base64 | tr -d '\n')
    git -c "http.extraheader=AUTHORIZATION: basic ${auth}" "$@"
  fi
}

files=(data/hackathons.json data/meta.json)
shopt -s nullglob
files+=(data/archive/*.json)
shopt -u nullglob
for file in "${files[@]}"; do
  python3 -c 'import json, sys; json.load(open(sys.argv[1], encoding="utf-8"))' "$file"
done

index=$(mktemp -u)
trap 'rm -f "$index"' EXIT
export GIT_INDEX_FILE="$index"
git read-tree --empty
git add --force -- "${files[@]}"
tree=$(git write-tree)

parent=""
if git_remote fetch --quiet --depth=1 "$remote" "$branch" 2>/dev/null; then
  parent=$(git rev-parse FETCH_HEAD)
  if [ "$(git rev-parse "${parent}^{tree}")" = "$tree" ]; then
    echo "Nothing changed: the data branch is already up to date."
    exit 0
  fi
fi

summary=$(python3 -c '
import json
meta = json.load(open("data/meta.json", encoding="utf-8"))
print("{active} active, {added} new, {archived} archived".format(**meta))
')
commit=$(git \
  -c user.name="github-actions[bot]" \
  -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
  commit-tree "$tree" ${parent:+-p "$parent"} -m "data: ${summary}")
git_remote push --quiet "$remote" "${commit}:refs/heads/${branch}"
echo "Published ${commit} to ${branch}: ${summary}"
