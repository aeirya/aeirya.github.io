#!/usr/bin/env python3
"""Local-only photo ordering editor. Run from a clone of aeirya.github.io."""
import argparse
import base64
import hashlib
import json
import mimetypes
import os
from pathlib import Path
import secrets
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import unquote, urlsplit
import webbrowser

import yaml

ROOT = Path(os.environ.get("PHOTO_EDITOR_ROOT", Path(__file__).resolve().parents[1]))
GALLERY = "_data/photos.yml"
MANIFEST = "_data/photo_thumbnails.json"

def git(root, *args):
    result = subprocess.run(["git", *args], cwd=root, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "Git command failed")
    return result.stdout.strip()

def parse(raw):
    photos = yaml.safe_load(raw)
    nodes = yaml.compose(raw, Loader=yaml.SafeLoader)
    if not isinstance(photos, list) or not photos or not isinstance(nodes, yaml.SequenceNode):
        raise ValueError("Expected a nonempty YAML list of photos")
    if any(not isinstance(p, dict) or not isinstance(p.get("image"), str) for p in photos):
        raise ValueError("Every photo must have an image path")
    ids = [p["image"] for p in photos]
    if len(set(ids)) != len(ids):
        raise ValueError("Photo image paths must be unique")
    return photos, nodes

def reorder(raw, order, captions=None):
    photos, nodes = parse(raw)
    ids = [p["image"] for p in photos]
    if not isinstance(order, list) or any(not isinstance(x, str) for x in order):
        raise ValueError("Invalid photo order")
    if len(order) != len(ids) or set(order) != set(ids):
        raise ValueError("Order must contain each existing photo exactly once")
    captions = {} if captions is None else captions
    if not isinstance(captions, dict) or any(
        key not in ids or not isinstance(value, str) or len(value) > 500
        or any(ord(c) < 32 or ord(c) == 127 for c in value)
        for key, value in captions.items()
    ):
        raise ValueError("Invalid caption (maximum 500 characters, single line)")
    expected = {p["image"]: dict(p) for p in photos}
    changed = set()
    for key, value in captions.items():
        current = expected[key]
        if value == (current.get("caption") or ""):
            continue
        changed.add(key)
        if value:
            current["caption"] = value
        else:
            current.pop("caption", None)
    if ids == order and not changed:
        return raw
    # Keep each complete YAML entry, including caption, fields and comments.
    lines = raw.splitlines(keepends=True)
    starts = [n.start_mark.line for n in nodes.value]
    if any(not lines[i].startswith("- ") for i in starts):
        raise ValueError("Expected block-style YAML entries beginning with '- '")
    blocks = dict(zip(ids, ["".join(lines[a:b]).rstrip("\r\n")
                           for a, b in zip(starts, starts[1:] + [len(lines)])]))
    for key in changed:
        # Only edited entries are reserialized; untouched entries remain verbatim.
        blocks[key] = yaml.safe_dump([expected[key]], allow_unicode=True,
                                     sort_keys=False, width=1000).rstrip("\r\n")
    result = "".join(lines[:starts[0]]) + "\n\n".join(blocks[i] for i in order) + "\n"
    if yaml.safe_load(result) != [expected[i] for i in order]:
        raise ValueError("Reordering would change photo metadata; refusing to write")
    return result

def digest(raw):
    return hashlib.sha256(raw.encode()).hexdigest()

def atomic_write(path, raw):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as f:
        tmp = Path(f.name)
        f.write(raw)
    try:
        tmp.chmod(path.stat().st_mode & 0o777)
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)

class Editor:
    def __init__(self, root, auto_sync=False):
        self.auto_sync = auto_sync
        self.root = root
        self.path = root / GALLERY
        self.pending = None
        self.media = {}

    def state(self):
        if self.auto_sync and not self.pending:
            if git(self.root, "status", "--porcelain"):
                raise RuntimeError("Dedicated checkout has local changes; inspect it before syncing")
            git(self.root, "fetch", "origin", "master")
            git(self.root, "merge", "--ff-only", "FETCH_HEAD")
            if git(self.root, "rev-parse", "HEAD") != git(self.root, "rev-parse", "FETCH_HEAD"):
                raise RuntimeError("Dedicated checkout has unpublished commits; inspect it before continuing")
        raw = self.path.read_text(encoding="utf-8")
        photos, _ = parse(raw)
        manifest_path = self.root / MANIFEST
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        self.media = {}
        def media(path):
            if not isinstance(path, str):
                raise ValueError("Invalid media path")
            target = (self.root / path.lstrip("/")).resolve()
            if not target.is_relative_to((self.root / "assets/images/photos").resolve()):
                raise ValueError("Photo path outside gallery")
            key = hashlib.sha256(path.encode()).hexdigest()
            self.media[key] = target
            return "/media/" + key
        cards = []
        for p in photos:
            original = p["image"]
            preview = manifest.get(original, {}).get("src", original)
            if not (self.root / preview.lstrip("/")).is_file():
                preview = original
            cards.append(dict(id=original, thumb=media(preview), full=media(original),
                              caption=str(p.get("caption") or ""),
                              label=str(p.get("alt") or Path(original).name)))
        return dict(photos=cards, revision=digest(raw), pending=bool(self.pending))

    def publish(self, order, revision, captions=None):
        raw = self.path.read_text(encoding="utf-8")
        # A failed push can be retried without creating a duplicate commit.
        if self.pending:
            sha, pending_order, pending_revision = self.pending
            if git(self.root, "rev-parse", "HEAD") != sha or digest(raw) != pending_revision:
                raise RuntimeError("Local commit or gallery changed; resolve manually before retrying")
            if order != pending_order or reorder(raw, order, captions) != raw:
                raise RuntimeError("Retry the pending order before making further changes")
        else:
            if digest(raw) != revision:
                raise RuntimeError("Gallery changed on disk; reload the editor before publishing")
            updated = reorder(raw, order, captions)
            if updated == raw:
                return dict(message="No changes to publish", revision=revision)
            if git(self.root, "branch", "--show-current") != "master":
                raise RuntimeError("Switch to master before publishing")
            if git(self.root, "status", "--porcelain", "--", GALLERY):
                raise RuntimeError("Gallery has local changes; commit or restore them first")
            if git(self.root, "diff", "--cached", "--name-only"):
                raise RuntimeError("Unstage existing changes before publishing")
            git(self.root, "fetch", "origin", "master")
            if git(self.root, "rev-parse", "HEAD") != git(self.root, "rev-parse", "FETCH_HEAD"):
                raise RuntimeError("Local master differs from origin/master; sync it first, then reload")
            atomic_write(self.path, updated)
            try:
                git(self.root, "commit", "--only", "-m", "Update photo gallery order and captions", "--", GALLERY)
            except RuntimeError as e:
                # Restore only if nobody else modified the file in the meantime.
                if self.path.read_text(encoding="utf-8") == updated:
                    atomic_write(self.path, raw)
                raise e
            sha = git(self.root, "rev-parse", "HEAD")
            self.pending = (sha, order[:], digest(updated))
        try:
            git(self.root, "push", "origin", "HEAD:refs/heads/master")
        except RuntimeError as e:
            raise RuntimeError("Order committed locally, but push failed. Retry without changing order. " + str(e))
        self.pending = None
        return dict(message="Published " + sha[:8] + " to origin/master",
                    revision=digest(self.path.read_text(encoding="utf-8")))

HTML = r'''<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Photo gallery editor</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f7f8;color:#18212b;font:15px system-ui,sans-serif}
header{position:sticky;top:0;z-index:5;background:#fff;border-bottom:1px solid #dce1e6;padding:14px max(16px,calc((100vw - 1100px)/2))}
h1{font-size:21px;margin:0 0 5px}p{margin:5px 0;color:#586674}.toolbar{display:flex;flex-wrap:wrap;gap:8px;align-items:center;margin-top:12px}
button{font:inherit;border:1px solid #b8c2cd;background:white;border-radius:6px;padding:8px 12px;cursor:pointer;color:inherit}button:disabled{opacity:.45;cursor:default}
.primary{background:#1b5b79;color:white;border-color:#1b5b79}.status{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px;margin-top:8px}.error{color:#a12727}
main{width:min(1100px,calc(100vw - 32px));margin:18px auto 60px}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}
.grid.row-mode{display:flex;flex-direction:column;gap:14px}.photo-row{padding:8px;border:1px solid #c5ced5;border-radius:6px;background:#fff}.row-bar{display:flex;align-items:center;gap:6px;margin-bottom:8px}.row-bar strong{margin-right:auto}.row-handle{cursor:grab}.row-handle:active{cursor:grabbing}.photo-row.row-dragging{opacity:.45}.photo-row.row-target{outline:3px solid #4ea8de;outline-offset:1px}.row-photos{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.row-photos article{min-width:0}.row-photos .controls{flex-wrap:wrap;justify-content:flex-end;left:8px}.row-photos .caption-input{margin-bottom:0}
.caption-input{display:block;width:100%;font:inherit;padding:9px;border:1px solid #c5ced5;border-radius:4px;margin:5px 0 10px;background:white;color:#18212b}.caption-input:focus{outline:2px solid #4ea8de}.tile{position:relative;aspect-ratio:1;overflow:hidden;background:#dce1e6;border-radius:3px;cursor:grab}.tile:active{cursor:grabbing}.tile img{width:100%;height:100%;object-fit:cover;display:block;pointer-events:none}
.tile.dragging{opacity:.45}.tile.target{outline:4px solid #4ea8de;outline-offset:-4px}.num{position:absolute;top:8px;left:8px;background:#17242bd9;color:white;padding:4px 8px;border-radius:4px;font-weight:650}
.controls{position:absolute;right:8px;top:8px;display:flex;gap:3px}.controls button,.controls a{padding:5px 8px;background:#fffffff0;border:0;border-radius:4px;text-decoration:none;color:#17242b;font-size:14px}
.label{position:absolute;bottom:0;left:0;right:0;padding:20px 10px 8px;color:white;background:linear-gradient(transparent,#000b);font-size:13px;pointer-events:none}
@media(max-width:800px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:500px){.grid{grid-template-columns:1fr}}
</style>
<header><h1>Photo gallery editor</h1><p>Drag photos to reorder them, or switch to Move rows to rearrange three-photo groups. Edit captions directly below each photo; leave blank to hide a caption.</p>
<div class="toolbar"><button id="undo">Undo</button><button id="reset">Reset</button><button class="primary" id="publish">Save &amp; push</button><button id="rows" type="button" aria-pressed="false">Move rows</button><span id="count"></span></div>
<div class="status" id="status" role="status" aria-live="polite"></div></header>
<main><div class="grid" id="grid"></div></main>
<script>
const $=id=>document.getElementById(id);
let photos=[], original=[], order=[], captions={}, originalCaptions={}, history=[], revision='', dragging=null, rowDragging=null, rowMode=false, busy=false, pending=false;
const token='__TOKEN__';
const same=(a,b)=>a.length===b.length && a.every((v,i)=>v===b[i]);
function status(msg,error=false){$('status').textContent=msg;$('status').classList.toggle('error',error)}
function snapshot(){return {order:order.slice(),captions:{...captions}}}
function changed(){return !same(order,original)||order.some(id=>captions[id]!==originalCaptions[id])}
function update(){
 const dirty=changed();
 $('rows').disabled=busy||pending;
 $('rows').setAttribute('aria-pressed',String(rowMode));
 $('rows').textContent=rowMode?'Move individual photos':'Move rows';
 $('undo').disabled=busy||pending||!history.length;
 $('reset').disabled=busy||pending||!dirty;
 $('publish').disabled=busy||(!dirty&&!pending);
 $('publish').textContent=pending?'Retry push':'Save & push';
 $('count').textContent=order.length+' photos · '+(pending?'local commit pending':dirty?'unsaved changes':'saved');
}
function move(id,to){
 if(busy||pending)return;
 const from=order.indexOf(id);
 if(from<0||to<0||to>=order.length||from===to)return;
 history.push(snapshot());order.splice(from,1);order.splice(to,0,id);render();status('');
}
function reorderedRows(items, from, to) {
 const count=Math.floor(items.length/3);
 if(!Number.isInteger(from)||!Number.isInteger(to)||from<0||to<0||from>=count||to>=count||from===to)return null;
 const next=items.slice();
 const row=next.splice(from*3,3);
 next.splice(to*3,0,...row);
 return next;
}
function moveRow(from,to){
 if(busy||pending)return;
 const next=reorderedRows(order,from,to);
 if(!next)return;
 history.push(snapshot());order=next;render();status('');
}
function clearRowDrag(){
 rowDragging=null;
 document.querySelectorAll('.row-dragging,.row-target').forEach(x=>x.classList.remove('row-dragging','row-target'));
}
function render(){
 const lookup=new Map(photos.map(p=>[p.id,p]));
 const grid=$('grid');grid.classList.toggle('row-mode',rowMode);
 const cards=order.map((id,i)=>{
  const p=lookup.get(id), card=document.createElement('article'), tile=document.createElement('div');
  tile.className='tile';tile.draggable=!busy&&!pending;tile.title=p.label;
  const img=document.createElement('img');img.src=p.thumb;img.alt=p.label;img.loading='lazy';img.draggable=false;
  const num=document.createElement('span');num.className='num';num.textContent=i+1;
  const label=document.createElement('div');label.className='label';label.textContent=captions[id];label.hidden=!captions[id];
  const controls=document.createElement('div');controls.className='controls';
  for(const [text,delta,desc] of [['←',-1,'Move earlier'],['→',1,'Move later']]){
   const b=document.createElement('button');b.textContent=text;b.title=desc;b.setAttribute('aria-label',desc+' '+p.label);
   b.disabled=busy||pending||i+delta<0||i+delta>=order.length;b.onclick=()=>move(id,i+delta);controls.append(b);
  }
  const link=document.createElement('a');link.href=p.full;link.target='_blank';link.rel='noopener';link.textContent='↗';link.title='Open original';link.setAttribute('aria-label','Open original '+p.label);controls.append(link);
  tile.append(img,num,controls,label);
  tile.ondragstart=e=>{if(busy||pending){e.preventDefault();return}dragging=id;e.dataTransfer.setData('text/plain',id);e.dataTransfer.effectAllowed='move';tile.classList.add('dragging')};
  tile.ondragover=e=>{if(dragging&&dragging!==id){e.preventDefault();e.dataTransfer.dropEffect='move';tile.classList.add('target')}};
  tile.ondragleave=()=>tile.classList.remove('target');
  tile.ondrop=e=>{if(!dragging)return;e.preventDefault();tile.classList.remove('target');const source=dragging;dragging=null;move(source,i)};
  tile.ondragend=()=>{dragging=null;document.querySelectorAll('.dragging,.target').forEach(x=>x.classList.remove('dragging','target'))};
  const field=document.createElement('input');field.type='text';field.className='caption-input';
  field.maxLength=500;field.placeholder='Add caption…';field.value=captions[id];
  field.setAttribute('aria-label','Caption for '+p.label);field.disabled=busy||pending;
  field.oninput=()=>{history.push(snapshot());captions[id]=field.value;label.textContent=field.value;label.hidden=!field.value;update();};
  card.append(tile,field);return card;
 });
 if(!rowMode){grid.replaceChildren(...cards)}else{
  const rows=[], count=Math.floor(cards.length/3);
  for(let start=0;start<cards.length;start+=3){
   const index=start/3, complete=index<count;
   const group=document.createElement('section');group.className='photo-row';
   const bar=document.createElement('div');bar.className='row-bar';
   const title=document.createElement('strong');title.textContent='Row '+(index+1)+(complete?'':' (incomplete)');bar.append(title);
   if(complete){
    const handle=document.createElement('span');handle.className='row-handle';handle.textContent='⠿ Drag row';handle.title='Drag all three photos';handle.draggable=!busy&&!pending;
    handle.ondragstart=e=>{if(busy||pending){e.preventDefault();return}rowDragging=index;e.dataTransfer.setData('text/plain','row:'+index);e.dataTransfer.effectAllowed='move';group.classList.add('row-dragging')};
    handle.ondragend=clearRowDrag;bar.append(handle);
    for(const [text,delta,desc] of [['↑',-1,'Move row up'],['↓',1,'Move row down']]){
     const b=document.createElement('button');b.textContent=text;b.title=desc;b.setAttribute('aria-label',desc+' '+(index+1));b.disabled=busy||pending||index+delta<0||index+delta>=count;b.onclick=()=>moveRow(index,index+delta);bar.append(b);
    }
    group.ondragover=e=>{if(rowDragging!==null&&rowDragging!==index){e.preventDefault();e.dataTransfer.dropEffect='move';group.classList.add('row-target')}};
    group.ondragleave=e=>{if(!group.contains(e.relatedTarget))group.classList.remove('row-target')};
    group.ondrop=e=>{if(rowDragging===null)return;e.preventDefault();const source=rowDragging;clearRowDrag();moveRow(source,index)};
   }
   const inner=document.createElement('div');inner.className='row-photos';inner.append(...cards.slice(start,start+3));group.append(bar,inner);rows.push(group);
  }
  grid.replaceChildren(...rows);
 }update();
}
$('rows').onclick=()=>{rowMode=!rowMode;render()};
$('undo').onclick=()=>{if(history.length){const previous=history.pop();order=previous.order;captions=previous.captions;render();status('')}};
$('reset').onclick=()=>{history.push(snapshot());order=original.slice();captions={...originalCaptions};render();status('')};
$('publish').onclick=async()=>{
 if(!confirm(pending?'Retry publishing the local commit?':'Commit photo order and captions and push to origin/master?'))return;
 busy=true;render();status('Publishing…');
 try{
  const res=await fetch('/api/publish',{method:'POST',headers:{'Content-Type':'application/json','X-Photo-Editor-Token':token},body:JSON.stringify({order,revision,captions})});
  const data=await res.json();pending=!!data.pending;if(!res.ok)throw Error(data.error);
  revision=data.revision;original=order.slice();originalCaptions={...captions};history=[];status(data.message);
 }catch(e){status(e.message,true)}finally{busy=false;render()}
};
async function init(){
 try{const res=await fetch('/api/state');const data=await res.json();if(!res.ok)throw Error(data.error);
 photos=data.photos;order=photos.map(p=>p.id);original=order.slice();captions=Object.fromEntries(photos.map(p=>[p.id,p.caption]));originalCaptions={...captions};revision=data.revision;pending=data.pending;render();
 if(pending)status('A local commit is waiting to be pushed.');
 }catch(e){status(e.message,true)}
}
update();init();
</script></html>'''

def make_handler(editor, token, port, origin=None, password=None):
    origin = origin or f"http://127.0.0.1:{port}"
    host = urlsplit(origin).netloc
    expected_auth = ("Basic " + base64.b64encode(("photos:" + password).encode()).decode()
                     if password else None)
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

        def reply(self, status, obj):
            self.send_bytes(status, json.dumps(obj).encode(), "application/json; charset=utf-8")

        def authorized(self):
            if self.headers.get("Host") != host:
                self.reply(403, dict(error="Unrecognized host"))
                return False
            if expected_auth and not secrets.compare_digest(
                    self.headers.get("Authorization", "").encode(), expected_auth.encode()):
                self.send_response(401)
                self.send_header("WWW-Authenticate", 'Basic realm="Photo editor", charset="UTF-8"')
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return False
            return True

        def do_GET(self):
            if not self.authorized():
                return
            path = urlsplit(self.path).path
            try:
                if path == "/":
                    return self.send_bytes(200, HTML.replace("__TOKEN__", token).encode(), "text/html; charset=utf-8")
                if path == "/api/state":
                    return self.reply(200, editor.state())
                if path.startswith("/media/"):
                    target = editor.media.get(unquote(path[7:]))
                    if target and target.is_file():
                        return self.send_bytes(200, target.read_bytes(), mimetypes.guess_type(target)[0] or "application/octet-stream")
                self.reply(404, dict(error="Not found"))
            except (ValueError, OSError, RuntimeError) as e:
                self.reply(400, dict(error=str(e)))

        def do_POST(self):
            if not self.authorized():
                return
            if (self.path != "/api/publish"
                or self.headers.get("Origin") != origin
                or not secrets.compare_digest(self.headers.get("X-Photo-Editor-Token", ""), token)):
                return self.reply(403, dict(error="Local editor requests only"))
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 1024 * 1024:
                    raise ValueError("Invalid request size")
                body = json.loads(self.rfile.read(size))
                if not isinstance(body, dict):
                    raise ValueError("Expected an object")
                result = editor.publish(body.get("order"), body.get("revision"), body.get("captions"))
                self.reply(200, dict(**result, pending=False))
            except (ValueError, OSError, RuntimeError) as e:
                self.reply(409, dict(error=str(e), pending=bool(editor.pending)))
    return Handler

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    origin = os.environ.get("PHOTO_EDITOR_ORIGIN")
    password_file = os.environ.get("PHOTO_EDITOR_PASSWORD_FILE")
    password = Path(password_file).read_text().strip() if password_file else None
    if origin and (not password or len(password) < 16):
        parser.error("Remote mode requires a password file with at least 16 characters")
    if origin:
        parsed = urlsplit(origin)
        if parsed.scheme not in ("http", "https") or not parsed.netloc or parsed.path or parsed.query or parsed.fragment or parsed.username:
            parser.error("PHOTO_EDITOR_ORIGIN must be an origin without path or credentials")
    editor = Editor(ROOT, auto_sync=bool(origin))
    editor.state()  # Fail early on invalid gallery data.
    url = origin or f"http://127.0.0.1:{args.port}"
    bind = "0.0.0.0" if origin else "127.0.0.1"
    with HTTPServer((bind, args.port), make_handler(editor, secrets.token_hex(32), args.port, origin, password)) as server:
        print("Photo editor: " + url, flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

if __name__ == "__main__":
    main()
