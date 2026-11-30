# Local photo order editor

Run from a local checkout of the homepage (on master, synced with origin/master):

```sh
python3 -m venv .venv-photo
source .venv-photo/bin/activate
python -m pip install PyYAML
python _tools/photo_editor.py
```

Open http://127.0.0.1:8765 if it does not open automatically. Drag photos to reorder them, or use the arrow buttons; Undo and Reset are available. The grid uses the same square thumbnails and responsive column count as the public gallery. The ↗ button opens the original photo. The editor uses files in the local checkout, so clone without sparse checkout.

**Save & push** asks for confirmation, then reorders only `_data/photos.yml`, commits only that file, and pushes to `origin/master`. Git must already be configured with your GitHub credentials and commit identity. The editor refuses stale master, dirty gallery files, unrelated staged changes, and invalid photo lists. No force pushes, image modifications, or browser-stored credentials. A failed push leaves the commit locally; retry the same order while the editor is running, or resolve the Git error manually after restarting. If origin advanced, reconcile using Git rather than force-pushing.

The server listens only on 127.0.0.1 and does not expose a public editing endpoint. Stop with Ctrl+C. Optional flags: `--port 8766`, `--no-browser`.

For future use, sync your checkout before starting: `git pull --ff-only origin master`.

To test the editor: `python -m unittest discover -s _tools -p 'test_photo_editor.py'`.
