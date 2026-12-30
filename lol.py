import os
import json
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

TOKEN = os.environ.get("PULL_TOKEN", "CHANGE_ME_LONG_RANDOM")
STORE = []            # последние записи в памяти
STORE_MAX = 5000

HTML = """
<!doctype html>
<html>
<head><meta charset="utf-8"><title>probe</title></head>
<body>
<script>
async function fp() {
  const out = {};
  out.screen = { w: screen.width, h: screen.height, colorDepth: screen.colorDepth, availW: screen.availWidth, availH: screen.availHeight };
  out.timezone = Intl.DateTimeFormat().resolvedOptions().timeZone;
  out.language = navigator.language;
  out.languages = navigator.languages;
  out.platform = navigator.platform;
  out.userAgent = navigator.userAgent;
  out.cookiesEnabled = navigator.cookieEnabled;
  out.doNotTrack = navigator.doNotTrack;
  out.hardwareConcurrency = navigator.hardwareConcurrency;
  out.deviceMemory = navigator.deviceMemory || null;
  out.touch = 'ontouchstart' in window;
  out.maxTouchPoints = navigator.maxTouchPoints || 0;
  out.vendor = navigator.vendor;
  out.webgl = (() => {
    try {
      const c = document.createElement('canvas');
      const gl = c.getContext('webgl') || c.getContext('experimental-webgl');
      if (!gl) return null;
      const dbg = gl.getExtension('WEBGL_debug_renderer_info');
      return dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER);
    } catch(e) { return null; }
  })();
  out.canvasHash = (() => {
    try {
      const c = document.createElement('canvas');
      c.width = 200; c.height = 50;
      const ctx = c.getContext('2d');
      ctx.textBaseline = 'top'; ctx.font = '14px Arial';
      ctx.fillStyle = '#f60'; ctx.fillRect(125,1,62,20);
      ctx.fillStyle = '#069'; ctx.fillText('fingerprint', 2, 15);
      return c.toDataURL().slice(-32);
    } catch(e) { return null; }
  })();
  out.audioHash = await (async () => {
    try {
      const AC = window.OfflineAudioContext || window.webkitOfflineAudioContext;
      const ctx = new AC(1, 44100, 44100);
      const o = ctx.createOscillator();
      o.type = 'triangle'; o.frequency.value = 10000;
      const comp = ctx.createDynamicsCompressor();
      o.connect(comp); comp.connect(ctx.destination); o.start(0);
      const buf = await ctx.startRendering();
      const data = buf.getChannelData(0).slice(4500, 5000);
      let sum = 0; for (let i=0;i<data.length;i++) sum += Math.abs(data[i]);
      return sum.toString();
    } catch(e) { return null; }
  })();
  await fetch('/collect', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(out)
  });
}
fp();
</script>
<p>probe active</p>
</body>
</html>
"""

def client_ip():
    cf = request.headers.get("CF-Connecting-IP")
    if cf:
        return cf
    xff = request.headers.get("X-Forwarded-For", "")
    if xff:
        return xff.split(",")[0].strip()
    return request.remote_addr

@app.route("/")
def index():
    return render_template_string(HTML)

@app.route("/collect", methods=["POST"])
def collect():
    entry = {
        "ts": datetime.utcnow().isoformat(timespec="seconds") + "Z",
        "ip": client_ip(),
        "remote_addr": request.remote_addr,
        "headers": dict(request.headers),
        "js": request.get_json(silent=True) or {}
    }
    STORE.append(entry)
    if len(STORE) > STORE_MAX:
        del STORE[: len(STORE) - STORE_MAX]
    print("[Z] captured", entry["ip"])
    return jsonify({"ok": True})

@app.route("/dump")
def dump():
    if request.args.get("token") != TOKEN:
        return jsonify({"error": "forbidden"}), 403
    after = request.args.get("after")
    rows = STORE
    if after:
        rows = [r for r in STORE if r["ts"] > after]
    return jsonify({"count": len(rows), "visits": rows})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 8080)))
