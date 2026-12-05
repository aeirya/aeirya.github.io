#!/usr/bin/env python3
"""Narrow localhost-only Docker Compose controls for the personal-site editor."""
import argparse
import json
import secrets
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PORT = 8768
ORIGIN = "http://127.0.0.1:8767"
MAX_OUTPUT = 100_000
ACTION_LOCK = threading.Lock()


def command_for(action, compose):
    container_cli = ["kiri"] if sys.platform == "darwin" and shutil.which("kiri") else ["docker"]
    base = container_cli + ["compose", "-p", "aeirya-website", "-f", str(compose), "--profile", "preview"]
    commands = {
        "status": base + ["ps", "--format", "{{.Service}}: {{.State}} ({{.Status}})"],
        "start": base + ["up", "-d", "editor", "jekyll"],
        "stop": base + ["stop", "jekyll"],
        "restart": base + ["restart", "jekyll"],
        "build": base + ["run", "--rm", "--no-deps", "jekyll", "bundle", "exec", "jekyll", "build", "--source", "/workspace", "--destination", "/tmp/site", "--safe"],
        "logs": base + ["logs", "--tail=100"],
    }
    if action not in commands:
        raise ValueError("Unsupported local control action")
    return commands[action]


def run_action(action, compose):
    with ACTION_LOCK:
        try:
            result = subprocess.run(command_for(action, compose), capture_output=True,
                                    text=True, timeout=240, check=False)
            output = (result.stdout + result.stderr)[-MAX_OUTPUT:]
            return {"ok": result.returncode == 0, "action": action,
                    "output": output or ("Completed." if result.returncode == 0 else "Command failed."),
                    "returncode": result.returncode}
        except subprocess.TimeoutExpired as error:
            output = (error.stdout or b"") + (error.stderr or b"")
            if isinstance(output, bytes):
                output = output.decode(errors="replace")
            return {"ok": False, "action": action,
                    "output": (output + "\nTimed out after 240 seconds.")[-MAX_OUTPUT:],
                    "returncode": 124}


def make_handler(token, compose):
    class Handler(BaseHTTPRequestHandler):
        def send_json(self, status, data, cors=False):
            body = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            if cors:
                self.send_header("Access-Control-Allow-Origin", ORIGIN)
                self.send_header("Vary", "Origin")
            self.end_headers()
            self.wfile.write(body)

        def local_request(self, require_token):
            if self.headers.get("Host") != f"127.0.0.1:{PORT}":
                return False
            if require_token and (self.headers.get("Origin") != ORIGIN or
                    not secrets.compare_digest(self.headers.get("X-Local-Control-Token", ""), token)):
                return False
            return True

        def do_OPTIONS(self):
            if self.headers.get("Host") != f"127.0.0.1:{PORT}" or self.headers.get("Origin") != ORIGIN:
                return self.send_json(403, {"error": "Local website editor only"})
            self.send_response(204)
            self.send_header("Access-Control-Allow-Origin", ORIGIN)
            self.send_header("Access-Control-Allow-Methods", "POST, GET, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Local-Control-Token")
            self.send_header("Access-Control-Max-Age", "300")
            self.send_header("Vary", "Origin")
            self.end_headers()

        def do_GET(self):
            if self.path != "/health" or not self.local_request(False):
                return self.send_json(403, {"error": "Localhost only"})
            self.send_json(200, {"ok": True})

        def do_POST(self):
            cors = self.headers.get("Origin") == ORIGIN
            if self.path != "/api/control" or not self.local_request(True):
                return self.send_json(403, {"error": "Local website editor only"}, cors)
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 1024:
                    raise ValueError("Invalid request size")
                payload = json.loads(self.rfile.read(length))
                if not isinstance(payload, dict) or not isinstance(payload.get("action"), str):
                    raise ValueError("Expected a control action")
                result = run_action(payload["action"], compose)
                self.send_json(200 if result["ok"] else 500, result, True)
            except (ValueError, json.JSONDecodeError) as error:
                self.send_json(400, {"error": str(error)}, cors)

        def log_message(self, fmt, *args):
            print(f"local-control: {fmt % args}", flush=True)

    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--token-file", type=Path, required=True)
    parser.add_argument("--port", type=int, default=PORT)
    args = parser.parse_args()
    token = args.token_file.read_text().strip()
    if len(token) < 32:
        raise SystemExit("Local control token must contain at least 32 characters")
    compose = args.root.resolve() / "_tools" / "local-compose.yaml"
    with ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(token, compose)) as server:
        print(f"Local website controls listening on 127.0.0.1:{args.port}", flush=True)
        server.serve_forever()
