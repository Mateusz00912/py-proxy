#!/usr/bin/env python3
"""Panel przegladarkowy do wyboru proxy (By Naonew).

Odpal:  python app.py   (albo dwuklik start.bat)
Sam otwiera przegladarke, pokazuje liste proxy, a po kliknieciu kraju
automatycznie testuje IP/kraj przez to proxy. Ruch przegladarki mozesz
dodatkowo puscic przez lokalne proxy 127.0.0.1:8899.
"""
import json
import os
import socket
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from menu import connect_through, handle, load_proxies

WEB_PORT = 8000
PROXY_PORT = 8899

proxies = load_proxies()
STATE = {"up": proxies[0]}


def ip_info(up):
    """Pobiera IP i kraj widziane przez wybrane proxy (przez ip-api.com po HTTP)."""
    s = connect_through(up, "ip-api.com", 80)
    try:
        s.sendall(b"GET /json/?fields=query,country,countryCode,city HTTP/1.1\r\n"
                  b"Host: ip-api.com\r\nUser-Agent: py-proxy\r\nConnection: close\r\n\r\n")
        data = b""
        while True:
            chunk = s.recv(4096)
            if not chunk:
                break
            data += chunk
    finally:
        s.close()
    # shortcut: zakladam odpowiedz z naglowkiem Connection: close, bez chunked (ip-api tak odpowiada)
    body = data.split(b"\r\n\r\n", 1)[-1]
    return json.loads(body.decode("utf-8", "replace"))


HTML = r"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PROXY - By Naonew</title>
<style>
  * { box-sizing: border-box; }
  body {
    margin: 0; min-height: 100vh; font-family: Segoe UI, system-ui, sans-serif;
    color: #e8ecf4; background: radial-gradient(1200px 600px at 50% -10%, #1b2a4a, #0b1120 60%);
    display: flex; flex-direction: column; align-items: center; padding: 32px 16px 48px;
  }
  .brand { letter-spacing: 6px; color: #7aa2ff; font-size: 13px; text-transform: uppercase; }
  h1 { margin: 4px 0 2px; font-size: 54px; letter-spacing: 10px;
       background: linear-gradient(90deg,#8ab4ff,#67e8f9); -webkit-background-clip: text;
       background-clip: text; color: transparent; }
  .sub { color: #94a3b8; margin-bottom: 26px; font-size: 14px; }
  .hero {
    width: 100%; max-width: 620px; background: #111a2e; border: 1px solid #22304e;
    border-radius: 18px; padding: 22px 26px; text-align: center; margin-bottom: 26px;
    box-shadow: 0 10px 40px rgba(0,0,0,.4);
  }
  .hero .flag { font-size: 54px; line-height: 1; }
  .hero .ip { font-size: 30px; font-weight: 700; margin-top: 6px; }
  .hero .loc { color: #9fb3d1; margin-top: 2px; }
  .hero .label { color: #64748b; font-size: 12px; text-transform: uppercase; letter-spacing: 2px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fill,minmax(180px,1fr));
          gap: 14px; width: 100%; max-width: 620px; }
  .card {
    background: #131d33; border: 1px solid #243150; border-radius: 14px;
    padding: 16px; cursor: pointer; transition: .15s; display: flex; align-items: center; gap: 12px;
  }
  .card:hover { border-color: #3b82f6; transform: translateY(-2px); background: #16233d; }
  .card.active { border-color: #22d3ee; box-shadow: 0 0 0 2px rgba(34,211,238,.35); }
  .card .cflag { font-size: 30px; }
  .card .cname { font-weight: 600; }
  .card .ctype { color: #7c8aa6; font-size: 12px; }
  .spin { display: inline-block; width: 16px; height: 16px; border: 3px solid #334; border-top-color: #67e8f9;
          border-radius: 50%; animation: s .8s linear infinite; vertical-align: -3px; }
  @keyframes s { to { transform: rotate(360deg); } }
  .foot { color: #64748b; font-size: 13px; margin-top: 26px; text-align: center; max-width: 560px; }
  code { background: #0d1626; padding: 2px 7px; border-radius: 6px; color: #8ab4ff; }
</style>
</head>
<body>
  <div class="brand">By Naonew</div>
  <h1>PROXY</h1>
  <div class="sub">Kliknij kraj - test IP zrobi sie sam</div>

  <div class="hero">
    <div class="label">Twoje IP przez wybrane proxy</div>
    <div class="flag" id="flag">&#127760;</div>
    <div class="ip" id="ip"><span class="spin"></span></div>
    <div class="loc" id="loc">laduje...</div>
  </div>

  <div class="grid" id="grid"></div>

  <div class="foot">
    Aby <b>przegladarka</b> korzystala z wybranego proxy, ustaw w niej proxy HTTP
    <code>127.0.0.1:8899</code>. Test powyzej robi sie automatycznie i nie wymaga niczego.
  </div>

<script>
function flagOf(cc){
  if(!cc) return "\uD83C\uDF10";
  return [...cc.toUpperCase()].map(c=>String.fromCodePoint(127397+c.charCodeAt(0))).join("");
}
let PROXIES = [];
async function load(){
  PROXIES = await (await fetch("/api/proxies")).json();
  const g = document.getElementById("grid");
  g.innerHTML = "";
  PROXIES.forEach((p,i)=>{
    const d = document.createElement("div");
    d.className = "card"; d.id = "card"+i;
    d.innerHTML = `<div class="cflag">${flagOf(p.code)}</div>
      <div><div class="cname">${p.country}</div>
      <div class="ctype">${p.type==="direct"?"bez proxy":p.type}</div></div>`;
    d.onclick = ()=>test(i);
    g.appendChild(d);
  });
  test(0);            // auto-test na starcie
}
async function test(i){
  document.querySelectorAll(".card").forEach(c=>c.classList.remove("active"));
  document.getElementById("card"+i)?.classList.add("active");
  document.getElementById("ip").innerHTML = '<span class="spin"></span>';
  document.getElementById("loc").textContent = "testuje...";
  document.getElementById("flag").textContent = "\u23F3";
  try{
    const r = await (await fetch("/api/test?i="+i)).json();
    if(r.ok){
      document.getElementById("flag").textContent = flagOf(r.countryCode);
      document.getElementById("ip").textContent = r.query;
      document.getElementById("loc").textContent = `${r.country}${r.city?" - "+r.city:""}`;
    }else{
      document.getElementById("flag").textContent = "\u26A0\uFE0F";
      document.getElementById("ip").textContent = "blad";
      document.getElementById("loc").textContent = r.error || "nie udalo sie polaczyc";
    }
  }catch(e){
    document.getElementById("ip").textContent = "blad";
    document.getElementById("loc").textContent = ""+e;
  }
}
load();
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            self._send(200, "text/html; charset=utf-8", HTML.encode("utf-8"))
        elif u.path == "/api/proxies":
            self._send(200, "application/json", json.dumps(proxies).encode())
        elif u.path == "/api/test":
            try:
                i = int(parse_qs(u.query).get("i", ["0"])[0])
                up = proxies[i]
            except (ValueError, IndexError):
                self._send(400, "application/json", b'{"ok":false,"error":"zly index"}')
                return
            STATE["up"] = up
            try:
                info = ip_info(up)
                info["ok"] = True
            except Exception as e:
                info = {"ok": False, "error": str(e)}
            self._send(200, "application/json", json.dumps(info).encode())
        else:
            self._send(404, "text/plain", b"not found")

    def log_message(self, *a):
        pass


def forward_server():
    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind(("127.0.0.1", PROXY_PORT))
    except OSError:
        return
    srv.listen(100)
    while True:
        client, _ = srv.accept()
        threading.Thread(target=handle, args=(client, STATE["up"]), daemon=True).start()


def main():
    threading.Thread(target=forward_server, daemon=True).start()
    url = f"http://127.0.0.1:{WEB_PORT}"
    print(f"Panel dziala: {url}")
    if not os.environ.get("PYPROXY_NOOPEN"):
        print("Otwieram przegladarke...")
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        ThreadingHTTPServer(("127.0.0.1", WEB_PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nZatrzymuje.")


if __name__ == "__main__":
    main()
