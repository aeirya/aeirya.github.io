#!/usr/bin/env python3
"""Local website workspace; no public listening port or Docker socket."""
import argparse
import json
import os
from pathlib import Path, PurePosixPath
import secrets
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import Request, urlopen

from photo_editor import Editor, GALLERY, HTML as PHOTO_HTML, atomic_write, digest, git, reorder

ROOT = Path(os.environ.get("WEBSITE_ROOT", "/workspace"))
REMOTE = "https://github.com/aeirya/aeirya.github.io.git"
MAX_PAGE = 1024 * 1024
GITHUB_ORIGINS = {
    prefix + "aeirya/aeirya.github.io" + suffix
    for prefix in ("https://github.com/", "git@github.com:",
                   "ssh://git@github.com/", "ssh://git@github.com:22/",
                   "ssh://git@ssh.github.com:443/")
    for suffix in ("", ".git", "/", ".git/")
}

def names(root, *args):
    result = subprocess.run(["git", *args], cwd=root, check=True, stdout=subprocess.PIPE)
    return [s.decode("utf-8") for s in result.stdout.split(b"\0") if s]

def editable(path):
    p = PurePosixPath(path)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        return False
    if path == GALLERY:
        return False
    if path == "_data/navigation.yml":
        return True
    if any(part.startswith(".") or (part.startswith("_") and part not in
           ("_posts", "_pages")) for part in p.parts):
        return False
    if p.name.lower() in ("readme.md", "license.md", "changelog.md", "staticman.yml"):
        return False
    if p.suffix.lower() not in (".md", ".markdown", ".html", ".css", ".js"):
        return False
    return True

class Workspace:
    def __init__(self, root, remote=REMOTE):
        self.root = root.resolve()
        self.remote = remote
        self.gallery = Editor(self.root)
        self.write_lock = threading.Lock()

    def verify(self):
        branch = git(self.root, "branch", "--show-current")
        if not branch:
            raise RuntimeError("Check out a local branch to use the website workspace.")
        allowed = GITHUB_ORIGINS if self.remote == REMOTE else {self.remote}
        for kind, args in (("origin", ()), ("push", ("--push",))):
            urls = git(self.root, "remote", "get-url", "--all", *args, "origin").splitlines()
            if len(urls) != 1 or urls[0] not in allowed:
                raise RuntimeError(f"Unexpected {kind} URL. Use an HTTPS or SSH remote for "
                                   "aeirya/aeirya.github.io (only one remote URL).")
        # Docker has HTTPS credentials, not the host's SSH agent. Never change
        # the user's configured origin; use the known HTTPS endpoint ourselves.
        if self.remote == REMOTE and git(self.root, "ls-remote", "--get-url", REMOTE) != REMOTE:
            raise RuntimeError("A local Git URL rewrite redirects the editor's HTTPS endpoint. "
                               "Remove that rewrite from this checkout or use a clean clone.")
        return branch

    def pages(self):
        return sorted(p for p in names(self.root, "ls-files", "-z")
                      if editable(p) and self.valid_file(p))

    def valid_file(self, path):
        target = self.root / path
        return (target.is_file() and not target.is_symlink()
                and target.resolve().is_relative_to(self.root)
                and target.stat().st_size <= MAX_PAGE)

    def get_page(self, path):
        if path not in self.pages():
            raise ValueError("Not an editable tracked page")
        raw = (self.root / path).read_text(encoding="utf-8")
        return {"path": path, "content": raw, "revision": digest(raw)}

    def save_page(self, path, content, revision):
        old = self.get_page(path)
        if old["revision"] != revision:
            raise RuntimeError("File changed on disk; reload it before saving")
        if not isinstance(content, str) or len(content.encode()) > MAX_PAGE or "\0" in content:
            raise ValueError("Invalid page content")
        if content != old["content"]:
            atomic_write(self.root / path, content)
        return {"message": "Draft saved locally", "revision": digest(content)}

    def save_photos(self, order, captions, revision):
        target = self.root / GALLERY
        raw = target.read_text(encoding="utf-8")
        if digest(raw) != revision:
            raise RuntimeError("Gallery changed on disk; reload it before saving")
        updated = reorder(raw, order, captions)
        if updated != raw:
            atomic_write(target, updated)
        return {"message": "Photo draft saved locally", "revision": digest(updated), "pending": False}

    def status(self):
        branch = self.verify()
        changed = names(self.root, "diff", "--no-renames", "--name-only", "-z", "HEAD")
        untracked = names(self.root, "ls-files", "--others", "--exclude-standard", "-z")
        staged = names(self.root, "diff", "--cached", "--name-only", "-z")
        remote_ref = "refs/remotes/origin/" + branch
        ahead = (git(self.root, "log", "--oneline", remote_ref + "..HEAD")
                 if git(self.root, "for-each-ref", "--count=1", "--format=%(refname)", remote_ref) == remote_ref
                 else "")
        return {"changed": changed, "untracked": untracked, "staged": staged,
                "ahead": ahead, "branch": branch,
                "diff": git(self.root, "--literal-pathspecs", "diff", "--no-ext-diff", "HEAD",
                            "--", *changed)[:150000] if changed else "",
                "head": git(self.root, "rev-parse", "--short", "HEAD")}

    def fetch(self, branch="master", *, all_branches=False):
        if all_branches:
            git(self.root, "fetch", "--no-tags", "--prune", self.remote,
                "+refs/heads/*:refs/remotes/origin/*")
        else:
            git(self.root, "fetch", "--no-tags", self.remote,
                f"+refs/heads/{branch}:refs/remotes/origin/{branch}")
        try:
            return git(self.root, "rev-parse", "--verify", "refs/remotes/origin/" + branch)
        except RuntimeError as error:
            raise RuntimeError(f"Fetched GitHub branches. The current branch ({branch}) has no match on GitHub.") from error

    def sync(self):
        branch = self.verify()
        remote = self.fetch(branch, all_branches=True)
        if self.verify() != branch:
            raise RuntimeError("The checked-out branch changed during fetch. Fetch again to update it.")
        head = git(self.root, "rev-parse", "HEAD")
        if head == remote:
            return {"message": f"{branch} is up to date with GitHub."}
        if git(self.root, "rev-list", "--max-count=1", remote + ".." + head):
            raise RuntimeError(f"Fetched GitHub branches. {branch} has local commits and cannot fast-forward.")
        if names(self.root, "diff", "--cached", "--name-only", "-z"):
            raise RuntimeError("Fetched GitHub branches. Commit or unstage changes before updating this branch.")
        try:
            git(self.root, "merge", "--ff-only", "--no-overwrite-ignore", remote)
        except RuntimeError as error:
            raise RuntimeError(f"Fetched GitHub branches. Could not update {branch}: {error}") from error
        return {"message": f"Updated {branch} to {remote[:8]} from GitHub."}

    def rebuild_preview(self):
        endpoint = os.environ.get("WEBSITE_PREVIEW_URL")
        if not endpoint:
            raise RuntimeError("Start the local workspace with bash _tools/local-start.sh up to enable the preview.")
        request = Request(endpoint, method="POST", headers={"X-Jekyll-Preview": "rebuild"})
        try:
            with urlopen(request, timeout=100):
                return {"message": "Jekyll preview rebuilt."}
        except HTTPError as error:
            detail = error.read(4000).decode(errors="replace").strip()
            raise RuntimeError(detail or f"Jekyll returned HTTP {error.code}.") from error
        except (URLError, TimeoutError) as error:
            raise RuntimeError("Could not reach Jekyll. Start the preview with bash _tools/local-start.sh up and try again.") from error

    def update_preview(self, result):
        if not os.environ.get("WEBSITE_PREVIEW_URL"):
            return result
        try:
            result["message"] += " " + self.rebuild_preview()["message"]
        except RuntimeError as error:
            result["preview_error"] = f"Jekyll preview failed to rebuild. {error}"
        return result

    def publish(self, message):
        if self.verify() != "master":
            raise RuntimeError("Publishing the public website requires the master branch.")
        if not isinstance(message, str) or not message.strip() or len(message) > 200 or "\n" in message:
            raise ValueError("Enter a one-line commit message")
        remote = self.fetch()
        current = self.status()
        if current["staged"] or current["untracked"]:
            raise RuntimeError("Untracked or staged files exist. Inspect the checkout before publishing")
        # Never automatically merge divergent histories or force-push.
        try:
            git(self.root, "merge-base", "--is-ancestor", remote, "HEAD")
        except RuntimeError as error:
            raise RuntimeError("Remote master advanced or diverged. Reconcile local drafts with origin/master before publishing.") from error
        allowed = set(self.pages()) | {GALLERY}
        if any(p not in allowed for p in current["changed"]):
            raise RuntimeError("Changes outside supported pages; inspect the checkout manually")
        outgoing = names(self.root, "log", "--format=", "--name-only", "-z", remote + "..HEAD")
        if any(p not in allowed for p in outgoing):
            raise RuntimeError("Outgoing commits contain unsupported paths; inspect manually")
        if current["changed"]:
            git(self.root, "commit", "--only", "-m", message.strip(), "--", *current["changed"])
        if git(self.root, "rev-parse", "HEAD") == remote:
            return {"message": "Nothing to publish"}
        published = git(self.root, "rev-parse", "HEAD")
        try:
            git(self.root, "push", self.remote, published + ":refs/heads/master")
        except RuntimeError as error:
            raise RuntimeError("Commit saved locally; push failed. Resolve or retry Publish. " + str(error))
        # A push by URL need not advance the configured origin's tracking ref.
        # Only advance it if it still points at what we fetched.
        if git(self.root, "rev-parse", "refs/remotes/origin/master") == remote:
            git(self.root, "update-ref", "refs/remotes/origin/master", published, remote)
        return {"message": "Published " + published[:8] + " to master"}

PHOTO = (PHOTO_HTML
    .replace("Save &amp; push", "Save photo draft")
    .replace("Save & push", "Save photo draft")
    .replace("Commit photo order and captions and push to origin/master?", "Save photo order and captions locally?")
    .replace("status('Publishing…');", "status('Saving and rebuilding the preview…');")
    .replace("status(data.message);", "status([data.message,data.preview_error].filter(Boolean).join(' '),!!data.preview_error);")
    .replace("Photo gallery editor</h1>", 'Photo gallery editor</h1><p><a href="/">← Website workspace / publish</a></p>')
    .replace("saved order", "saved draft")
    .replace("update();init();", "window.addEventListener('beforeunload',e=>{if(changed()){e.preventDefault();e.returnValue=''}});update();init();"))

PAGE = r'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Personal website workspace</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f6f7;color:#18212b;font:15px system-ui,sans-serif}
header{background:white;border-bottom:1px solid #d5dce2;padding:18px 24px;position:sticky;top:0;z-index:2}
h1{font-size:23px;margin:0 0 10px}h2{font-size:16px;margin:0 0 12px}
a,button{font:inherit}button,.link{border:1px solid #b9c5cf;border-radius:6px;padding:8px 12px;background:white;color:#243746;text-decoration:none;cursor:pointer}
.primary{background:#1b5b79;color:white;border-color:#1b5b79}button:disabled{opacity:.5;cursor:default}
nav{display:flex;flex-wrap:wrap;gap:8px;align-items:center}#status{margin-top:10px;white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}
main{display:grid;grid-template-columns:260px minmax(0,1fr);gap:16px;padding:20px;max-width:1500px;margin:auto}
aside,section{background:white;border:1px solid #d5dce2;border-radius:8px;padding:16px;min-width:0}
#pages{display:flex;flex-direction:column;gap:3px;max-height:68vh;overflow:auto}
#pages button{text-align:left;border:0;padding:7px;overflow-wrap:anywhere;font-size:13px}
#pages button.selected{background:#dcebf3}input,textarea{font:inherit;border:1px solid #b9c5cf;border-radius:5px;padding:9px;width:100%}
textarea{height:55vh;resize:vertical;font:13px/1.5 ui-monospace,SFMono-Regular,monospace;tab-size:2}
pre{white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.45 ui-monospace,monospace;background:#f5f6f7;padding:12px;max-height:45vh;overflow:auto}
.bar{display:flex;align-items:center;gap:10px;margin-bottom:12px;flex-wrap:wrap}
small{color:#586674}.wide{grid-column:2}.error{color:#a12727}
@media(max-width:740px){main{grid-template-columns:1fr;padding:10px}.wide{grid-column:1}#pages{max-height:35vh}}
</style>
<header><h1>Personal website workspace</h1><nav>
<a class="link" href="/photos/">Photo gallery</a>
<a class="link" href="http://127.0.0.1:4000/" target="_blank" rel="noopener">Jekyll preview ↗</a>
<button id="rebuild">Rebuild preview</button>
<button id="sync">Fetch from GitHub</button>
<button class="primary" id="publish">Publish to GitHub</button><small id="head"></small>
</nav><div id="status" role="status" aria-live="polite"></div></header>
<main><aside><h2>Pages and site files</h2><input id="filter" placeholder="Find a page…"><div id="pages"></div></aside>
<section><div class="bar"><h2 id="filename">Select a page</h2><button class="primary" id="save" disabled>Save draft</button><button id="reload" disabled>Reload</button></div>
<textarea id="source" disabled spellcheck="false" aria-label="Page source"></textarea>
<small>Save a draft to update the preview. Use Rebuild preview after editing files outside the editor.</small></section>
<section class="wide"><h2>Saved changes</h2><div id="changes"></div>
<details><summary>Review file diff</summary><pre id="diff"></pre></details>
<button id="review">Refresh change list</button>
<label for="message">Commit message</label><input id="message" value="Update personal website"></section></main>
<script>
const $=id=>document.getElementById(id),token='__TOKEN__';
let files=[],active=null,revision='',saved='',branch='',busy=false;
function dirty(){return active!==null&&$('source').value!==saved}
function notice(message,error=false){$('status').textContent=message;$('status').classList.toggle('error',error)}
function report(result){
 notice([result.message,result.preview_error].filter(Boolean).join(' '),!!result.preview_error);
}
async function api(url,body){
 const opts=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-Website-Token':token},body:JSON.stringify(body)};
 const res=await fetch(url,opts),data=await res.json();if(!res.ok)throw Error(data.error||'Request failed');return data;
}
function buttons(){
 for(const id of ['sync','review','rebuild'])$(id).disabled=busy;
 $('publish').disabled=busy||branch!=='master';
 $('save').disabled=busy||!dirty();
 $('reload').disabled=busy||!active;
 $('source').disabled=busy||!active;
}
async function run(fn){if(busy)return;busy=true;buttons();try{await fn()}catch(e){notice(e.message,true)}finally{busy=false;buttons()}}
function list(){const query=$('filter').value.toLowerCase();$('pages').replaceChildren(...files.filter(p=>p.toLowerCase().includes(query)).map(p=>{const b=document.createElement('button');b.textContent=p;b.classList.toggle('selected',p===active);b.onclick=()=>openPage(p);return b}))}
async function load(path){const data=await api('/api/page?path='+encodeURIComponent(path));active=path;revision=data.revision;saved=data.content;$('source').value=saved;$('filename').textContent=path;list()}
function openPage(path){if(dirty()&&!confirm('Discard unsaved text?'))return;run(()=>load(path))}
async function refresh(){
 const [pages,s]=await Promise.all([api('/api/pages'),api('/api/status')]);
 files=pages.files;
 branch=s.branch;
 list();
 $('head').textContent=branch+' · '+s.head;
 $('publish').title=branch==='master'?'':'Publishing requires the master branch.';
 $('changes').textContent=[...s.changed.map(x=>'Modified: '+x),...s.staged.map(x=>'Staged: '+x),
  ...s.untracked.map(x=>'Untracked: '+x),s.ahead?'Unpublished commits:\n'+s.ahead:''].filter(Boolean).join('\n')||'No saved local changes';
 $('changes').style.whiteSpace='pre-wrap';
 $('diff').textContent=s.diff||'No uncommitted diff';
}
$('source').oninput=buttons;$('filter').oninput=list;
$('save').onclick=()=>run(async()=>{
 notice('Saving and rebuilding the preview…');
 const data=await api('/api/save',{path:active,content:$('source').value,revision});
 saved=$('source').value;
 revision=data.revision;
 report(data);
 await refresh();
});
$('reload').onclick=()=>openPage(active);
$('review').onclick=()=>run(refresh);
$('rebuild').onclick=()=>run(async()=>{
 notice('Rebuilding the preview from saved files…');
 report(await api('/api/rebuild-preview',{}));
 await refresh();
});
$('sync').onclick=()=>{
 if(dirty()){notice('Save or discard unsaved text first.',true);return}
 run(async()=>{
  notice('Fetching from GitHub…');
  const result=await api('/api/sync',{});
  await refresh();
  if(active && files.includes(active)) {
   await load(active);
  } else if(active) {
   active=null;
   $('source').value='';
   $('filename').textContent='Select a page';
  }
  report(result);
 });
};
$('publish').onclick=()=>{if(dirty()){notice('Save the current draft first.',true);return}if(!confirm('Commit all saved supported changes and push to GitHub master?'))return;run(async()=>{try{notice((await api('/api/git-publish',{message:$('message').value})).message)}finally{await refresh()}})};
window.addEventListener('beforeunload',e=>{if(dirty()){e.preventDefault();e.returnValue=''}});
buttons();run(refresh);
</script></html>'''

def make_handler(workspace, port, token):
    origin = f"http://127.0.0.1:{port}"
    host = urlsplit(origin).netloc

    class Handler(BaseHTTPRequestHandler):
        def send_bytes(self, status, content, mime):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self'; frame-ancestors 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(content)

        def reply(self, status, data):
            self.send_bytes(status, json.dumps(data).encode(), "application/json; charset=utf-8")

        def do_GET(self):
            if self.headers.get("Host") != host:
                return self.reply(403, {"error": "Localhost only"})
            parsed = urlsplit(self.path)
            path = parsed.path
            try:
                if path in ("/", "/photos/"):
                    html = PAGE if path == "/" else PHOTO
                    return self.send_bytes(200, html.replace("__TOKEN__", token).encode(), "text/html; charset=utf-8")
                if path == "/api/pages":
                    return self.reply(200, {"files": workspace.pages()})
                if path == "/api/page":
                    return self.reply(200, workspace.get_page(parse_qs(parsed.query).get("path", [""])[0]))
                if path == "/api/status":
                    return self.reply(200, workspace.status())
                if path == "/api/state":
                    return self.reply(200, workspace.gallery.state())
                if path.startswith("/media/"):
                    import mimetypes
                    target = workspace.gallery.media.get(path[7:])
                    if target and target.is_file():
                        return self.send_bytes(200, target.read_bytes(), mimetypes.guess_type(target)[0] or "application/octet-stream")
                self.reply(404, {"error": "Not found"})
            except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
                self.reply(409, {"error": str(e)})

        def do_POST(self):
            if (self.headers.get("Host") != host or self.headers.get("Origin") != origin or
                not secrets.compare_digest(self.headers.get("X-Website-Token",
                    self.headers.get("X-Photo-Editor-Token", "")), token)):
                return self.reply(403, {"error": "Local workspace requests only"})
            try:
                length = int(self.headers.get("Content-Length", "0"))
                if not 0 < length <= 2 * MAX_PAGE:
                    raise ValueError("Invalid request size")
                b = json.loads(self.rfile.read(length))
                if not isinstance(b, dict):
                    raise ValueError("Expected object")
                with workspace.write_lock:
                    if self.path == "/api/save":
                        result = workspace.update_preview(
                            workspace.save_page(b.get("path"), b.get("content"), b.get("revision")))
                    elif self.path == "/api/publish":
                        result = workspace.update_preview(
                            workspace.save_photos(b.get("order"), b.get("captions"), b.get("revision")))
                    elif self.path == "/api/sync":
                        result = workspace.update_preview(workspace.sync())
                    elif self.path == "/api/rebuild-preview":
                        result = workspace.rebuild_preview()
                    elif self.path == "/api/git-publish":
                        result = workspace.publish(b.get("message"))
                    else:
                        return self.reply(404, {"error": "Not found"})
                self.reply(200, result)
            except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as e:
                self.reply(409, {"error": str(e), "pending": False})
    return Handler

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--bind", default="127.0.0.1")
    args = parser.parse_args()
    workspace = Workspace(ROOT)
    workspace.verify()
    with ThreadingHTTPServer((args.bind, args.port), make_handler(workspace, args.port, secrets.token_hex(32))) as server:
        print(f"Website workspace: http://127.0.0.1:{args.port}", flush=True)
        server.serve_forever()
