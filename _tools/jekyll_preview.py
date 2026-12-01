#!/usr/bin/env python3
"""Build and serve the local Jekyll preview from completed snapshots."""
import html
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
from urllib.parse import urlsplit


LIVE_RELOAD = b"""<script>
(() => {
    const revision = document.currentScript.dataset.previewRevision;
    async function check() {
        try {
            const response = await fetch('/__preview/revision', {cache: 'no-store'});
            if (response.ok && (await response.text()) !== revision) {
                location.reload();
                return;
            }
        } catch (_) {
            // The preview may be restarting.
        }
        setTimeout(check, 1500);
    }
    setTimeout(check, 1500);
})();
</script>"""


class Preview:
    def __init__(self, directory):
        self.directory = directory
        self.config = directory / "preview.yml"
        self.config.write_text("url: http://127.0.0.1:4000\n", encoding="utf-8")
        self.build_lock = threading.Lock()
        self.snapshot_lock = threading.Lock()
        self.snapshot = None
        self.error = "Building the Jekyll preview…"

    def rebuild(self):
        with self.build_lock:
            destination = Path(tempfile.mkdtemp(prefix="build-", dir=self.directory))
            installed = False
            try:
                result = subprocess.run(
                    ["bundle", "exec", "jekyll", "build", "--source", "/workspace",
                     "--config", f"/workspace/_config.yml,{self.config}",
                     "--destination", str(destination), "--safe", "--trace"],
                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                    timeout=90, check=False,
                )
                print(result.stdout, end="", flush=True)
                if result.returncode:
                    lines = result.stdout.splitlines()
                    errors = [line.strip() for line in lines if "Error:" in line]
                    raise RuntimeError("\n".join(errors[-2:] or lines[:6]) or "Jekyll build failed.")
                with self.snapshot_lock:
                    previous = self.snapshot
                    self.snapshot = destination
                    self.error = ""
                    installed = True
                if previous is not None:
                    shutil.rmtree(previous, ignore_errors=True)
            except (OSError, RuntimeError, subprocess.TimeoutExpired) as error:
                with self.snapshot_lock:
                    self.error = str(error)
                raise RuntimeError(str(error)) from error
            finally:
                if not installed:
                    shutil.rmtree(destination, ignore_errors=True)


def make_handler(preview):
    class Handler(SimpleHTTPRequestHandler):
        def end_headers(self):
            self.send_header("Cache-Control", "no-store")
            super().end_headers()

        def reply(self, status, content, mime="text/plain; charset=utf-8"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(content)

        def do_POST(self):
            if (self.path != "/__preview/rebuild"
                    or self.headers.get("Host") != "jekyll:4000"
                    or self.headers.get("Origin") is not None
                    or self.headers.get("X-Jekyll-Preview") != "rebuild"):
                return self.reply(403, b"Local editor only.")
            try:
                preview.rebuild()
            except RuntimeError as error:
                return self.reply(422, str(error).encode())
            self.reply(200, b"Jekyll preview rebuilt.")

        def list_directory(self, path):
            self.send_error(404)
            return None

        def log_request(self, code="-", size="-"):
            if self.path != "/__preview/revision":
                super().log_request(code, size)

        def send_head(self):
            with preview.snapshot_lock:
                snapshot = preview.snapshot
                revision = snapshot.name if snapshot else ""
                if urlsplit(self.path).path == "/__preview/revision":
                    return self.reply(200, revision.encode())
                script = LIVE_RELOAD.replace(
                    b"<script>", f'<script data-preview-revision="{revision}">'.encode(), 1
                )
                if snapshot is None:
                    message = html.escape(preview.error)
                    return self.reply(
                        503, f"<!doctype html><title>Jekyll preview</title><p>{message}</p>".encode() + script,
                        "text/html; charset=utf-8",
                    )

                self.directory = str(snapshot)
                target = Path(self.translate_path(self.path)).resolve()
                if not target.is_relative_to(snapshot):
                    return self.reply(404, b"File not found.")
                if target.is_dir() and urlsplit(self.path).path.endswith("/"):
                    target = (target / "index.html").resolve()
                    if not target.is_relative_to(snapshot):
                        return self.reply(404, b"File not found.")
                if target.suffix.lower() in {".html", ".htm"} and target.is_file():
                    content = target.read_bytes()
                    body_end = content.lower().rfind(b"</body>")
                    if body_end < 0:
                        body_end = len(content)
                    return self.reply(
                        200, content[:body_end] + script + content[body_end:],
                        "text/html; charset=utf-8",
                    )
                return super().send_head()

    return Handler


if __name__ == "__main__":
    def initial_build(preview):
        try:
            preview.rebuild()
        except RuntimeError as error:
            print(f"Jekyll preview startup failed: {error}", flush=True)

    with tempfile.TemporaryDirectory(prefix="jekyll-preview-") as directory:
        preview = Preview(Path(directory))
        with ThreadingHTTPServer(("0.0.0.0", 4000), make_handler(preview)) as server:
            threading.Thread(target=initial_build, args=(preview,), daemon=True).start()
            server.serve_forever()
