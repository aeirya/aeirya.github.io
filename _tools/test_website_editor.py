import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import HTTPServer
from photo_editor import GALLERY, git, parse
from website_editor import Workspace, make_handler, PHOTO

class WebsiteEditorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        self.root = base / "checkout"
        remote = base / "remote.git"
        git(base, "init", "--bare", "--initial-branch=master", str(remote))
        self.root.mkdir()
        git(self.root, "init", "--initial-branch=master")
        git(self.root, "config", "user.name", "Test")
        git(self.root, "config", "user.email", "test@example.invalid")
        git(self.root, "remote", "add", "origin", str(remote))
        (self.root / GALLERY).parent.mkdir()
        (self.root / GALLERY).write_text("- image: /assets/images/photos/a.jpg\n  caption: A\n- image: /assets/images/photos/b.jpg\n")
        (self.root / "index.md").write_text("---\ntitle: Home\n---\nHello\n")
        (self.root / "_config.yml").write_text("title: Home\n")
        git(self.root, "add", ".")
        git(self.root, "commit", "-m", "Original")
        git(self.root, "push", "origin", "master")
        self.ws = Workspace(self.root, str(remote))
        self.remote = remote

    def test_edit_page_and_photos_publish_single_commit(self):
        self.assertEqual(self.ws.pages(), ["index.md"])
        page = self.ws.get_page("index.md")
        self.ws.save_page("index.md", "Updated home\n", page["revision"])
        state = self.ws.gallery.state()
        order = [p["id"] for p in state["photos"]][::-1]
        self.ws.save_photos(order, {order[0]: "New caption"}, state["revision"])
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), git(self.root, "rev-parse", "origin/master"))
        self.assertEqual(set(self.ws.status()["changed"]), {"index.md", GALLERY})
        self.assertIn("Published", self.ws.publish("Update site")["message"])
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), git(self.root, "rev-parse", "origin/master"))
        self.assertEqual(parse((self.root / GALLERY).read_text())[0][0]["caption"], "New caption")
        self.assertFalse(self.ws.status()["changed"])

    def test_conflicts_and_unsupported_paths(self):
        page = self.ws.get_page("index.md")
        self.ws.save_page("index.md", "Draft\n", page["revision"])
        with self.assertRaises(RuntimeError):
            self.ws.save_page("index.md", "Stale\n", page["revision"])
        with self.assertRaises(ValueError):
            self.ws.get_page("_config.yml")
        with self.assertRaises(ValueError):
            self.ws.get_page("../index.md")
        with self.assertRaises(RuntimeError):
            self.ws.sync()
        (self.root / "_config.yml").write_text("title: Changed\n")
        with self.assertRaisesRegex(RuntimeError, "outside supported"):
            self.ws.publish("Do not commit")

    def test_push_retry(self):
        page = self.ws.get_page("index.md")
        self.ws.save_page("index.md", "Draft\n", page["revision"])
        hook = self.remote / "hooks/pre-receive"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        with self.assertRaisesRegex(RuntimeError, "push failed"):
            self.ws.publish("Draft")
        sha = git(self.root, "rev-parse", "HEAD")
        hook.unlink()
        self.ws.publish("Retry")
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), sha)

    def test_remote_advanced(self):
        other = self.root.parent / "other"
        git(self.root.parent, "clone", str(self.remote), str(other))
        git(other, "config", "user.name", "Test")
        git(other, "config", "user.email", "test@example.invalid")
        page = self.ws.get_page("index.md")
        (other / "index.md").write_text("Remote update\n")
        git(other, "commit", "-am", "Remote update")
        git(other, "push", "origin", "master")
        self.ws.save_page("index.md", "Local draft\n", page["revision"])
        with self.assertRaises(RuntimeError):
            self.ws.publish("Draft")
        self.assertEqual((self.root / "index.md").read_text(), "Local draft\n")

    def test_http_and_photo_drafts(self):
        server = HTTPServer(("127.0.0.1", 0), make_handler(self.ws, 0, "test"))
        port = server.server_address[1]
        server.RequestHandlerClass = make_handler(self.ws, port, "test")
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{port}"
        with urlopen(url + "/photos/") as response:
            self.assertIn(b"Save photo draft", response.read())
        self.assertNotIn("Save & push", PHOTO)
        with urlopen(url + "/api/state") as response:
            state = json.load(response)
        payload = json.dumps({"order": [p["id"] for p in state["photos"]][::-1],
                              "revision": state["revision"]}).encode()
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(url + "/api/publish", data=payload))
        self.assertEqual(err.exception.code, 403)
        headers = {"Origin": url, "X-Photo-Editor-Token": "test", "Content-Type": "application/json"}
        with urlopen(Request(url + "/api/publish", data=payload, headers=headers)) as response:
            self.assertIn("draft saved locally", json.load(response)["message"])
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), git(self.root, "rev-parse", "origin/master"))

if __name__ == "__main__":
    unittest.main()
