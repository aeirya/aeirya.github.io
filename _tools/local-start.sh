#!/usr/bin/env bash
# Run from any directory; secrets are kept outside the website checkout.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)"
export WEBSITE_TOKEN_FILE="${WEBSITE_TOKEN_FILE:-$HOME/.config/aeirya-website/github_token}"
umask 077
mkdir -p "$(dirname "$WEBSITE_TOKEN_FILE")"
if [ ! -s "$WEBSITE_TOKEN_FILE" ]; then
    printf '%s\n' 'Create a fine-grained GitHub PAT for aeirya/aeirya.github.io (Contents: read/write).' >&2
    read -r -s -p 'GitHub token: ' token
    printf '\n'
    test -n "$token"
    printf '%s' "$token" > "$WEBSITE_TOKEN_FILE"
    unset token
fi
chmod 600 "$WEBSITE_TOKEN_FILE"
docker info >/dev/null
compose=(docker compose -p aeirya-website -f "$here/local-compose.yaml" --profile preview)
case "${1:-up}" in
    up) "${compose[@]}" up -d --build editor ;;
    preview) "${compose[@]}" up -d --build editor jekyll ;;
    stop-preview) "${compose[@]}" stop jekyll ;;
    down) "${compose[@]}" down ;;
    logs) "${compose[@]}" logs --tail=100 ;;
    *) echo 'Usage: local-start.sh [up|preview|stop-preview|down|logs]' >&2; exit 2 ;;
esac
printf '\nEditor: http://127.0.0.1:8767/\nJekyll (if started): http://127.0.0.1:4000/\n'
