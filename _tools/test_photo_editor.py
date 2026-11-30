import base64
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from http.server import HTTPServer
from photo_editor import Editor, GALLERY, git, parse, reorder, make_handler

class PhotoEditorTests(unittest.TestCase):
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
        self.path = self.root / GALLERY
        self.path.parent.mkdir()
        # Copy the repository's actual gallery manifest to a temporary repository.
        self.raw = (Path(__file__).resolve().parents[1] / GALLERY).read_text()
        self.path.write_text(self.raw)
        git(self.root, "add", GALLERY)
        git(self.root, "commit", "-m", "Original")
        git(self.root, "push", "origin", "master")
        self.editor = Editor(self.root)
        self.state = self.editor.state()
        self.order = [p["id"] for p in self.state["photos"]]
        self.reverse = self.order[::-1]

    def test_reorder_preserves_every_entry(self):
        original, _ = parse(self.raw)
        output, _ = parse(reorder(self.raw, self.reverse))
        self.assertEqual(output, original[::-1])
        self.assertEqual(reorder(self.raw, self.order), self.raw)
        with self.assertRaises(ValueError):
            reorder(self.raw, self.reverse[:-1])
        with self.assertRaises(ValueError):
            reorder(self.raw, self.reverse[:-1] + self.reverse[:1])

    def test_publish_only_order_file(self):
        (self.root / "unrelated.txt").write_text("leave untouched")
        result = self.editor.publish(self.reverse, self.state["revision"])
        self.assertIn("Published", result["message"])
        self.assertEqual(git(self.root, "show", "--format=", "--name-only", "HEAD"), GALLERY)
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), git(self.root, "rev-parse", "origin/master"))
        self.assertEqual([p["id"] for p in self.editor.state()["photos"]], self.reverse)
        self.assertTrue((self.root / "unrelated.txt").exists())

    def test_reject_stale_and_staged_changes(self):
        with self.assertRaisesRegex(RuntimeError, "changed on disk"):
            self.editor.publish(self.reverse, "stale")
        (self.root / "unrelated.txt").write_text("leave untouched")
        git(self.root, "add", "unrelated.txt")
        with self.assertRaisesRegex(RuntimeError, "Unstage"):
            self.editor.publish(self.reverse, self.state["revision"])
        self.assertEqual(self.path.read_text(), self.raw)

    def test_push_retry(self):
        remote = Path(git(self.root, "remote", "get-url", "origin"))
        hook = remote / "hooks/pre-receive"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        with self.assertRaisesRegex(RuntimeError, "committed locally"):
            self.editor.publish(self.reverse, self.state["revision"])
        sha = git(self.root, "rev-parse", "HEAD")
        self.assertTrue(self.editor.pending)
        hook.unlink()
        self.editor.publish(self.reverse, self.state["revision"])
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), sha)
        self.assertFalse(self.editor.pending)

    def test_caption_edit_and_remove(self):
        original, _ = parse(self.raw)
        existing = next(p for p in original if p.get("caption"))
        missing = next(p for p in original if not p.get("caption"))
        edits = {existing["image"]: "", missing["image"]: 'Tehran: café # "猫" <b>'}
        updated = reorder(self.raw, self.reverse, edits)
        result, _ = parse(updated)
        expected = [dict(p) for p in original[::-1]]
        for p in expected:
            if p["image"] == existing["image"]:
                p.pop("caption")
            if p["image"] == missing["image"]:
                p["caption"] = edits[missing["image"]]
        self.assertEqual(result, expected)
        self.assertEqual(reorder(updated, self.reverse, edits), updated)
        self.editor.publish(self.reverse, self.state["revision"], edits)
        self.assertEqual(parse(self.path.read_text())[0], expected)
        self.assertEqual(git(self.root, "show", "--format=", "--name-only", "HEAD"), GALLERY)
        with self.assertRaises(ValueError):
            reorder(self.raw, self.order, {"unknown": "invalid"})
        with self.assertRaises(ValueError):
            reorder(self.raw, self.order, {self.order[0]: "x" * 501})

    def test_remote_authentication(self):
        server = HTTPServer(("127.0.0.1", 0), make_handler(self.editor, "test-token", 0))
        port = server.server_address[1]
        url = f"http://127.0.0.1:{port}"
        password = "test-long-password"
        server.RequestHandlerClass = make_handler(self.editor, "test-token", port, url, password)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with self.assertRaises(HTTPError) as err:
            urlopen(url + "/api/state")
        self.assertEqual(err.exception.code, 401)
        auth = "Basic " + base64.b64encode(("photos:" + password).encode()).decode()
        with urlopen(Request(url + "/api/state", headers={"Authorization": auth})) as response:
            self.assertEqual(len(json.load(response)["photos"]), len(self.order))
        body = json.dumps(dict(order=self.reverse, revision=self.state["revision"])).encode()
        headers = {"Authorization": auth, "Origin": "http://wrong.example",
                   "X-Photo-Editor-Token": "test-token", "Content-Type": "application/json"}
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(url + "/api/publish", data=body, headers=headers))
        self.assertEqual(err.exception.code, 403)
        headers["Origin"] = url
        with urlopen(Request(url + "/api/publish", data=body, headers=headers)) as response:
            self.assertIn("Published", json.load(response)["message"])

    def test_remote_sync_and_stale_publish(self):
        other = self.root.parent / "other"
        git(self.root.parent, "clone", git(self.root, "remote", "get-url", "origin"), str(other))
        git(other, "config", "user.name", "Test")
        git(other, "config", "user.email", "test@example.invalid")
        (other / GALLERY).write_text(reorder(self.raw, self.reverse))
        git(other, "commit", "-am", "Remote reorder")
        git(other, "push", "origin", "master")
        editor = Editor(self.root, auto_sync=True)
        state = editor.state()
        self.assertEqual([p["id"] for p in state["photos"]], self.reverse)
        with self.assertRaisesRegex(RuntimeError, "changed on disk"):
            editor.publish(self.order, self.state["revision"])

    def test_http_publish_and_access_control(self):
        server = HTTPServer(("127.0.0.1", 0), make_handler(self.editor, "test-token", 0))
        port = server.server_address[1]
        server.RequestHandlerClass = make_handler(self.editor, "test-token", port)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{port}"
        with urlopen(url + "/api/state") as response:
            self.assertEqual(len(json.load(response)["photos"]), len(self.order))
        with urlopen(url) as response:
            self.assertIn(b"test-token", response.read())
        body = json.dumps(dict(order=self.reverse, revision=self.state["revision"])).encode()
        with self.assertRaises(HTTPError) as err:
            urlopen(Request(url + "/api/publish", data=body))
        self.assertEqual(err.exception.code, 403)
        headers = {"Origin": url, "X-Photo-Editor-Token": "test-token", "Content-Type": "application/json"}
        with urlopen(Request(url + "/api/publish", data=body, headers=headers)) as response:
            self.assertIn("Published", json.load(response)["message"])

if __name__ == "__main__":
    unittest.main()
