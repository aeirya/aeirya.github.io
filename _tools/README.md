# Local photo order editor

Run from a local checkout of the homepage (on master, synced with origin/master):

```sh
python3 -m venv .venv-photo
source .venv-photo/bin/activate
python -m pip install PyYAML
python _tools/photo_editor.py
```

Open http://127.0.0.1:8765 if it does not open automatically. Drag photos to reorder them, or use the arrow buttons. Edit captions directly below each photo; an empty caption removes it. Undo and Reset cover both ordering and captions. The grid uses the same square thumbnails and responsive column count as the public gallery. The ↗ button opens the original photo. The editor uses files in the local checkout, so clone without sparse checkout.

**Save & push** asks for confirmation, then updates order and captions only in `_data/photos.yml`, commits only that file, and pushes to `origin/master`. Git must already be configured with your GitHub credentials and commit identity. The editor refuses stale master, dirty gallery files, unrelated staged changes, and invalid photo lists. No force pushes, image modifications, or browser-stored credentials. A failed push leaves the commit locally; retry the same order while the editor is running, or resolve the Git error manually after restarting. If origin advanced, reconcile using Git rather than force-pushing.

The server listens only on 127.0.0.1 and does not expose a public editing endpoint. Stop with Ctrl+C. Optional flags: `--port 8766`, `--no-browser`.

For future use, sync your checkout before starting: `git pull --ff-only origin master`.

To test the editor: `python -m unittest discover -s _tools -p 'test_photo_editor.py'`.

## Always-on Docker deployment (private network only)

Run the following on an authorized Docker host, e.g. KW3. The example uses its
Tailscale IP `100.88.82.87`, port `8766`, and username `photos`. Do not bind to
a public interface or expose this HTTP endpoint through a public proxy; Tailscale
encrypts the connection between devices. The app also requires a password.

1. Clone the repository (or pull the latest master in an existing checkout).
2. As the deployment administrator, create a directory **outside** the checkout
   to hold secrets. It should be mode 0700; the two files must be readable by the
   container's unprivileged user (mode 0444 inside the private directory).
   Use a GitHub fine-grained PAT limited to aeirya/aeirya.github.io with
   Contents read/write and no other optional permissions. Set an expiry and
   rotate it when needed. Never commit these secrets.
3. Example using Bash as the deployment administrator:

```bash
install -d -m 0700 /srv/photo-editor-secrets
read -rsp 'Repository-scoped GitHub token: ' token; echo
(umask 077; printf '%s' "$token" > /srv/photo-editor-secrets/github_token)
unset token
(umask 077; openssl rand -hex 24 > /srv/photo-editor-secrets/editor_password)
chmod 0444 /srv/photo-editor-secrets/github_token /srv/photo-editor-secrets/editor_password
export PHOTO_EDITOR_SECRET_DIR=/srv/photo-editor-secrets
export PHOTO_EDITOR_BIND_IP=100.88.82.87
export PHOTO_EDITOR_ORIGIN=http://100.88.82.87:8766
docker compose -f _tools/compose.yaml up -d --build
docker compose -f _tools/compose.yaml ps
```

Read the generated editor password locally from the secret directory and store it
in your password manager. From another authorized Tailscale device, visit
https://aeirya.github.io/photos/editor/ and follow the private link (or open
http://100.88.82.87:8766 directly), then log in as `photos`. GitHub Pages serves
only the landing page; the editor itself is hosted on KW3. A separate persistent volume
keeps the dedicated clone, which fast-forwards to origin/master on each editor
page load. The app commits only the ordering file; it never force-pushes.
A failed push can be retried while running; if restarted with an unpublished
commit, inspect the dedicated clone before resolving and restarting. The
container uses a read-only root filesystem and runs without root privileges.

To upgrade, pull the deployment checkout and repeat the compose up command with
the same environment variables. To stop it, use compose down (without -v).
