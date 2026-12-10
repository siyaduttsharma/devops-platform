#!/usr/bin/env bash
# Promote an image tag to an environment by committing it to the GitOps
# values file. Argo CD picks up the commit; Argo Rollouts runs the canary.
#
# Usage: promote-image.sh <environment> <image-tag>
set -euo pipefail

env="${1:?environment required}"
tag="${2:?image tag required}"
values="deploy/helm/control-plane/values-${env}.yaml"

[[ -f "$values" ]] || { echo "::error::no values file for env '$env'"; exit 1; }
[[ "$tag" =~ ^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$ ]] || { echo "::error::invalid tag '$tag'"; exit 1; }

current="$(yq '.image.tag' "$values")"
if [[ "$current" == "$tag" ]]; then
  echo "$env already at $tag; nothing to promote"
  exit 0
fi

yq -i ".image.tag = \"${tag}\"" "$values"

git config user.name "platform-release-bot"
git config user.email "platform-release-bot@users.noreply.github.com"
git add "$values"
git commit -m "deploy(control-plane): ${env} ${current} -> ${tag}" \
  -m "Promoted by ${GITHUB_WORKFLOW:-local} run ${GITHUB_RUN_ID:-n/a}"

# main moves quickly; rebase and retry instead of failing on a race.
for attempt in 1 2 3 4 5; do
  if git push origin HEAD:main; then
    exit 0
  fi
  echo "push rejected (attempt $attempt); rebasing"
  sleep $((attempt * 2))
  git pull --rebase origin main
done
echo "::error::failed to push promotion after 5 attempts"
exit 1
