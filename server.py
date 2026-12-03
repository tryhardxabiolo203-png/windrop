from __future__ import annotations
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from pathlib import Path
import uuid, time

SERVER_STATE: dict = {}
import sys as _sys
ROOT = Path(getattr(_sys, "_MEIPASS", Path(__file__).parent))

def start_server(port: int):
    app = Flask(__name__); CORS(app)
    pending: Path = SERVER_STATE["pending"]

    @app.get("/ping")
    def ping():
        return jsonify(name="Windows Desktop", ts=time.time())

    @app.get("/icon.png")
    def icon():
        return send_file(ROOT / "icon.png", mimetype="image/png")

    @app.get("/")
    def root(): return PAGE

    @app.get("/pair")
    def pair_route(): return PAGE

    @app.post("/upload")
    def upload():
        saved = []
        for f in request.files.getlist("file"):
            name = f.filename or f"blob-{uuid.uuid4().hex[:8]}"
            safe = f"{uuid.uuid4().hex[:8]}__{name}"
            dest = pending / safe
            f.save(dest); saved.append(name)
            bridge = SERVER_STATE.get("bridge")
            if bridge: bridge.incoming.emit("pending", str(dest))
        return jsonify(ok=True, saved=saved)

    @app.post("/text")
    def text():
        t = request.form.get("text", "")
        bridge = SERVER_STATE.get("bridge")
        if bridge: bridge.incoming.emit("message", t)
        return jsonify(ok=True)

    app.run(host="0.0.0.0", port=port, threaded=True, use_reloader=False)


PAGE = r"""
<!doctype html>
<html lang="es"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<link rel="apple-touch-icon" href="/icon.png">
<link rel="icon" href="/icon.png">
<title>Windrop · Windows Desktop</title>
<style>
  :root{color-scheme:dark;}
  *{box-sizing:border-box;-webkit-tap-highlight-color:transparent;}
  html,body{margin:0;background:
    radial-gradient(1200px 600px at 50% -200px, #0f2447 0%, transparent 60%),
    linear-gradient(180deg, #0b1220 0%, #060a16 100%);
    color:#f2f2f7;font:16px -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
    min-height:100vh;}
  .wrap{max-width:520px;margin:auto;padding:28px 18px 160px;}
  .top{display:flex;align-items:center;gap:12px;margin-bottom:22px;}
  .top img{width:44px;height:44px;border-radius:12px;}
  .top h1{font:700 20px -apple-system;margin:0;}
  .top p{font:500 12px -apple-system;margin:2px 0 0;color:#8e8e93;}
  .picker{
    background:linear-gradient(180deg, rgba(10,132,255,.18), rgba(10,132,255,.06));
    border:1.5px dashed rgba(10,132,255,.55);
    border-radius:22px;padding:28px 18px;text-align:center;cursor:pointer;
    transition:transform .15s ease, background .2s ease;
  }
  .picker:active{transform:scale(.98);}
  .picker .big{font:700 17px -apple-system;}
  .picker .sub{font:500 13px -apple-system;color:#9fb6d9;margin-top:4px;}
  input[type=file]{display:none;}
  .drawer{
    margin-top:22px;background:rgba(255,255,255,0.04);
    border:1px solid rgba(255,255,255,0.08);border-radius:22px;padding:14px;
    min-height:140px;
  }
  .drawer h3{font:600 14px -apple-system;margin:4px 6px 12px;color:#cfd4dc;}
  .grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;}
  .tile{position:relative;aspect-ratio:1/1;border-radius:14px;overflow:hidden;background:#111;}
  .tile img,.tile video{width:100%;height:100%;object-fit:cover;display:block;}
  .tile .badge{position:absolute;top:6px;left:6px;background:rgba(0,0,0,.6);
    color:#fff;font:600 10px -apple-system;padding:3px 7px;border-radius:999px;}
  .tile .rm{position:absolute;top:6px;right:6px;width:22px;height:22px;border-radius:11px;
    background:rgba(0,0,0,.65);color:#fff;font:700 13px -apple-system;line-height:22px;text-align:center;}
  .empty{color:#6e7681;text-align:center;font:500 13px -apple-system;padding:30px 0;}
  .footer{
    position:fixed;left:0;right:0;bottom:0;padding:14px 18px calc(14px + env(safe-area-inset-bottom));
    background:linear-gradient(180deg, rgba(6,10,22,0) 0%, rgba(6,10,22,.92) 40%);
  }
  .send{
    display:block;width:100%;max-width:520px;margin:0 auto;height:56px;
    background:#0a84ff;color:#fff;border:0;border-radius:28px;
    font:700 17px -apple-system;cursor:pointer;
    box-shadow:0 10px 30px rgba(10,132,255,.35);
  }
  .send:disabled{background:#2c2c2e;color:#6e7681;box-shadow:none;}
  .send:active{transform:scale(.99);}
  .progress{height:4px;background:rgba(255,255,255,.08);border-radius:2px;overflow:hidden;margin-top:10px;display:none;}
  .progress div{height:100%;width:0;background:#30d158;transition:width .2s ease;}
  .toast{position:fixed;top:14px;left:50%;transform:translateX(-50%);
    background:rgba(28,28,30,.95);color:#fff;padding:10px 16px;border-radius:14px;
    font:600 13px -apple-system;opacity:0;transition:opacity .25s ease;pointer-events:none;}
  .toast.on{opacity:1;}
</style>
</head><body>
<div class="wrap">
  <div class="top">
    <img src="/icon.png" alt="">
    <div>
      <h1>Windows Desktop</h1>
      <p>emparejado · toca para elegir fotos y vídeos</p>
    </div>
  </div>

  <label class="picker" for="file">
    <div class="big">Añadir desde la galería</div>
    <div class="sub">fotos y vídeos · selección múltiple</div>
  </label>
  <input id="file" type="file" accept="image/*,video/*" multiple>

  <div class="drawer">
    <h3 id="sel-h">Selección (0)</h3>
    <div id="grid" class="grid"></div>
    <div id="empty" class="empty">aún no has elegido nada</div>
  </div>
</div>

<div class="footer">
  <button id="send" class="send" disabled>Enviar archivos</button>
  <div id="prog" class="progress"><div></div></div>
</div>

<div id="toast" class="toast"></div>

<script>
const input = document.getElementById('file');
const grid  = document.getElementById('grid');
const empty = document.getElementById('empty');
const selH  = document.getElementById('sel-h');
const sendB = document.getElementById('send');
const prog  = document.getElementById('prog');
const bar   = prog.firstElementChild;
const toast = document.getElementById('toast');

let items = []; // {file, url, kind}

function toastMsg(t){
  toast.textContent = t; toast.classList.add('on');
  setTimeout(()=>toast.classList.remove('on'), 1600);
}

function render(){
  grid.innerHTML = '';
  for (const [i, it] of items.entries()){
    const tile = document.createElement('div');
    tile.className = 'tile';
    if (it.kind === 'video'){
      tile.innerHTML = `<video src="${it.url}" muted playsinline></video>
        <div class="badge">VIDEO</div><div class="rm" data-i="${i}">×</div>`;
    } else {
      tile.innerHTML = `<img src="${it.url}">
        <div class="rm" data-i="${i}">×</div>`;
    }
    grid.appendChild(tile);
  }
  selH.textContent = `Selección (${items.length})`;
  empty.style.display = items.length ? 'none' : 'block';
  sendB.disabled = items.length === 0;
  sendB.textContent = items.length
    ? `Enviar ${items.length} archivo${items.length>1?'s':''}`
    : 'Enviar archivos';
}

input.addEventListener('change', e => {
  for (const f of e.target.files){
    const kind = f.type.startsWith('video') ? 'video' : 'image';
    items.push({ file:f, url:URL.createObjectURL(f), kind });
  }
  input.value = '';
  render();
});

grid.addEventListener('click', e => {
  const r = e.target.closest('.rm');
  if (!r) return;
  const i = +r.dataset.i;
  URL.revokeObjectURL(items[i].url);
  items.splice(i, 1);
  render();
});

sendB.addEventListener('click', async () => {
  if (!items.length) return;
  sendB.disabled = true;
  prog.style.display = 'block'; bar.style.width = '0%';
  let done = 0;
  for (const it of items){
    const fd = new FormData();
    fd.append('file', it.file, it.file.name);
    try{
      await new Promise((res, rej) => {
        const xhr = new XMLHttpRequest();
        xhr.open('POST', '/upload');
        xhr.upload.onprogress = ev => {
          if (ev.lengthComputable){
            const frac = (done + ev.loaded/ev.total) / items.length;
            bar.style.width = (frac*100).toFixed(1)+'%';
          }
        };
        xhr.onload = () => xhr.status<400 ? res() : rej(xhr.status);
        xhr.onerror = () => rej('net');
        xhr.send(fd);
      });
      done++;
      bar.style.width = (done/items.length*100)+'%';
    } catch(err){
      toastMsg('fallo en envío'); break;
    }
  }
  toastMsg(`Enviado ${done}/${items.length}`);
  items.forEach(it => URL.revokeObjectURL(it.url));
  items = [];
  render();
  setTimeout(()=>{ prog.style.display='none'; bar.style.width='0%'; }, 1200);
});
</script>
</body></html>
"""
