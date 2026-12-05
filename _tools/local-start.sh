#!/usr/bin/env bash
# Run from any directory; secrets are kept outside the website checkout.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LOCAL_UID="$(id -u)" LOCAL_GID="$(id -g)"
export WEBSITE_TOKEN_FILE="${WEBSITE_TOKEN_FILE:-$HOME/.config/aeirya-website/github_token}"
umask 077
action="${1:-up}"
if [[ "$(uname -s)" == Darwin ]] && command -v kiri >/dev/null 2>&1; then
    container_cli=(kiri)
else
    container_cli=(docker)
fi
"${container_cli[@]}" ps >/dev/null
if [[ "$action" == up || "$action" == preview ]]; then
    mkdir -p "$(dirname "$WEBSITE_TOKEN_FILE")"
    if [ ! -s "$WEBSITE_TOKEN_FILE" ]; then
        token=""
        # Reuse the Mac's existing GitHub CLI login (including its keychain).
        if command -v gh >/dev/null 2>&1; then
            token="$(gh auth token --hostname github.com 2>/dev/null || true)"
        fi
        # Also support an existing HTTPS Git credential helper (e.g. osxkeychain).
        # Never allow Git to prompt or print the credential to the terminal.
        if [ -z "$token" ]; then
            for use_path in true false; do
                token="$(printf 'protocol=https\nhost=github.com\npath=aeirya/aeirya.github.io.git\n\n' |
                    GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/usr/bin/false GCM_INTERACTIVE=never \
                    git -c credential.interactive=never -c credential.useHttpPath="$use_path" credential fill 2>/dev/null |
                    sed -n 's/^password=//p' || true)"
                [ -z "$token" ] || break
            done
        fi
        if [ -z "$token" ]; then
            printf '%s\n' 'No reusable GitHub HTTPS login found on this Mac.' \
                'Install GitHub CLI if needed: brew install gh' \
                'Sign in through the browser: gh auth login --hostname github.com --web --git-protocol https' \
                'Then rerun this launcher. No manually created PAT is required.' >&2
            exit 1
        fi
        printf '%s' "$token" > "$WEBSITE_TOKEN_FILE"
        unset token
        printf '%s\n' 'Reused existing GitHub authentication for the local editor.'
    fi
    chmod 600 "$WEBSITE_TOKEN_FILE"
fi
compose=("${container_cli[@]}" compose -p aeirya-website -f "$here/local-compose.yaml" --profile preview)
case "$action" in
    up|preview) "${compose[@]}" up -d editor jekyll ;;
    rebuild) "${compose[@]}" up -d --build editor jekyll ;;
    stop-preview) "${compose[@]}" stop jekyll ;;
    down) "${compose[@]}" down ;;
    logs) "${compose[@]}" logs --tail=100 ;;
    *) echo 'Usage: local-start.sh [up|preview|rebuild|stop-preview|down|logs]' >&2; exit 2 ;;
esac
printf '\nEditor: http://127.0.0.1:8767/\nJekyll (if started): http://127.0.0.1:4000/\n'
