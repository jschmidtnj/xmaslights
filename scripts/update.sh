#!/usr/bin/env bash
set -euo pipefail

# Periodic updater for xmaslights on Raspberry Pi 5.
# Fetches the latest commits from GitHub and only restarts the service when changes are pulled.

REPO_DIR="${XMASLIGHTS_REPO_DIR:-/home/joshua/xmaslights}"
BRANCH="${XMASLIGHTS_BRANCH:-main}"
REPO_USER="${XMASLIGHTS_USER:-joshua}"
SERVICE_NAME="${XMASLIGHTS_SERVICE:-xmaslights.service}"

run_as_user() {
  if [[ "$(id -un)" == "$REPO_USER" ]]; then
    "$@"
  else
    sudo -u "$REPO_USER" -H bash -lc 'export PATH="$HOME/.pyenv/shims:$HOME/.local/bin:$PATH"; "$@"' _ "$@"
  fi
}

cd "$REPO_DIR"

run_as_user git fetch origin "$BRANCH" --quiet

LOCAL_SHA="$(run_as_user git rev-parse HEAD)"
REMOTE_SHA="$(run_as_user git rev-parse "origin/$BRANCH")"

if [[ "$LOCAL_SHA" == "$REMOTE_SHA" ]]; then
  exit 0
fi

echo "Updating xmaslights: $LOCAL_SHA -> $REMOTE_SHA"
CHANGED_FILES="$(run_as_user git diff --name-only "$LOCAL_SHA" "$REMOTE_SHA")"

run_as_user git pull --ff-only origin "$BRANCH"

if grep -Eq '^(pyproject\.toml|poetry\.lock)$' <<< "$CHANGED_FILES"; then
  echo "Dependencies changed; running poetry install --extras pi5..."
  run_as_user poetry install --extras pi5 --no-interaction
fi

echo "Restarting $SERVICE_NAME..."
systemctl restart "$SERVICE_NAME"
echo "Update complete."
