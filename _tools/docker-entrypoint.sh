#!/bin/sh
set -eu
test -s /run/secrets/github_token
test -s /run/secrets/editor_password
: "${PHOTO_EDITOR_ORIGIN:?Set the private browser origin}"
if [ ! -d /data/repo/.git ]; then
    git clone --depth=1 --single-branch --branch master https://github.com/aeirya/aeirya.github.io.git /data/repo
fi
cd /data/repo
test "$(git remote get-url origin)" = "https://github.com/aeirya/aeirya.github.io.git"
git config user.name "Photo gallery editor"
git config user.email "17977185+aeirya@users.noreply.github.com"
git config credential.helper ""
git config --add credential.helper /app/git-credential-photo
git config credential.useHttpPath true
exec python /app/photo_editor.py --no-browser
