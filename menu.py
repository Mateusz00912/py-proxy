#!/usr/bin/env python3
"""Interaktywne menu wyboru proxy (By Naonew).

Pokazuje tabelke proxy pod numerkami; wybierasz numer, a caly ruch
przegladarki idzie przez wybrane proxy (SOCKS5 / HTTP) albo bezposrednio.
Lista proxy jest w pliku proxies.json - mozesz ja dowolnie edytowac.
"""
import json
import os
import select
import socket
import struct
import sys
import threading
from urllib.parse import urlparse

os.system("")  # wlacza kolory ANSI na Windows
CYAN, YELLOW, GRAY, RESET = "\033[96m", "\033[93m", "\033[90m", "\033[0m"

CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proxies.json")
LISTEN_HOST, LISTEN_PORT = "127.0.0.1", 8899

BANNER = r"""
======================================================
   #####   #####    #####   #    #  #    #
   #    #  #    #   #     #   #  #    #  #
   #####   #####    #     #    ##      ##
   #       #   #    #     #    ##      ##
   #       #    #    #####    #  #      ##
======================================================
"""

DEFAULT_PROXIES = [
    {"name": "Bezposrednio", "country": "Twoje IP", "type": "direct", "host": "", "port": 0},
    {"name": "Codespaces tunel", "country": "NL Holandia", "type": "socks5", "host": "127.0.0.1", "port": 1080},
    {"name": "Przyklad VPS", "country": "DE Niemcy", "type": "http", "host": "1.2.3.4", "port": 8080},
]


def load_proxies():
    if os.path.exists(CONFIG):
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f)
    with open(CONFIG, "w", encoding="utf-8") as f:
        json.dump(DEFAULT_PROXIES, f, indent=2, ensure_ascii=False)
    return DEFAULT_PROXIES


# ---------- laczenie przez wybrane proxy ----------

def _recvn(s, n):
    buf = b""
    while len(buf) < n:
        chunk = s.recv(n - len(buf))
        if not chunk:
            raise OSError("proxy zamknelo polaczenie")
        buf += chunk
    return buf


def _http_connect(s, host, port):
    s.sendall(f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n".encode())
    resp = b""
    while b"\r\n\r\n" not in resp:
        chunk = s.recv(4096)
        if not chunk:
            raise OSError("upstream zamknal polaczenie")
        resp += chunk
    status = resp.split(b"\r\n", 1)[0]
    if b" 200 " not in status:
        raise OSError("upstream CONNECT: " + status.decode(errors="replace"))


def _socks5_connect(s, up, host, port):
    user, pw = up.get("user"), up.get("pass")
    methods = b"\x00" + (b"\x02" if user else b"")
    s.sendall(b"\x05" + bytes([len(methods)]) + methods)
    _, method = _recvn(s, 2)
    if method == 0x02:
        if not user:
            raise OSError("SOCKS5 wymaga logowania (user/pass w proxies.json)")
        s.sendall(b"\x01" + bytes([len(user)]) + user.encode()
                  + bytes([len(pw)]) + pw.encode())
        if _recvn(s, 2)[1] != 0x00:
            raise OSError("SOCKS5: zle haslo")
    elif method != 0x00:
        raise OSError("SOCKS5: brak wspolnej metody logowania")
    h = host.encode()
    s.sendall(b"\x05\x01\x00\x03" + bytes([len(h)]) + h + struct.pack(">H", port))
    rep = _recvn(s, 4)
    if rep[1] != 0x00:
        raise OSError("SOCKS5 CONNECT odrzucony (kod %d)" % rep[1])
    atyp = rep[3]
    if atyp == 0x01:
        _recvn(s, 4 + 2)
    elif atyp == 0x03:
        _recvn(s, _recvn(s, 1)[0] + 2)
    elif atyp == 0x04:
        _recvn(s, 16 + 2)


def connect_through(up, host, port):
    if up["type"] == "direct":
        return socket.create_connection((host, port), timeout=15)
    s = socket.create_connection((up["host"], up["port"]), timeout=15)
    try:
        if up["type"] == "socks5":
            _socks5_connect(s, up, host, port)
        elif up["type"] == "http":
            _http_connect(s, host, port)
        else:
            raise OSError("nieznany typ proxy: " + up.get("type", "?"))
    except Exception:
        s.close()
        raise
    return s


# ---------- lokalny serwer proxy ----------

def pipe(a, b):
    try:
        while True:
            r, _, x = select.select([a, b], [], [a, b], 60)
            if x or not r:
                break
            for s in r:
                data = s.recv(65535)
                if not data:
                    return
                (b if s is a else a).sendall(data)
    except OSError:
        pass


def handle(client, up):
    remote = None
    try:
        req = client.recv(65535)
        if not req:
            return
        method, target = req.split(b" ", 2)[:2]
        if method == b"CONNECT":                       # HTTPS
            host, _, port = target.partition(b":")
            remote = connect_through(up, host.decode(), int(port or 443))
            client.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        else:                                          # zwykly HTTP
            u = urlparse(target)
            remote = connect_through(up, u.hostname, u.port or 80)
            path = (u.path or "/") + (("?" + u.query) if u.query else "")
            rest = req.split(b"\r\n", 1)[1] if b"\r\n" in req else b""
            remote.sendall(f"{method.decode()} {path} HTTP/1.1\r\n".encode() + rest)
        pipe(client, remote)
    except Exception:
        try:
            client.sendall(b"HTTP/1.1 502 Bad Gateway\r\n\r\n")
        except OSError:
            pass
    finally:
        client.close()
        if remote:
            remote.close()


# ---------- menu ----------

def choose(proxies):
    print(CYAN + BANNER + RESET)
    print(YELLOW + "                     By  Naonew\n" + RESET)
    print("   #    KRAJ               PROXY")
    print("   " + "-" * 46)
    for i, p in enumerate(proxies, 1):
        addr = "-" if p["type"] == "direct" else f'{p["type"]}  {p["host"]}:{p["port"]}'
        print(f'   {i:<3}  {p["country"]:<17} {addr}')
    print(GRAY + "   (proxy edytujesz w pliku proxies.json)" + RESET)
    print()
    while True:
        c = input("Wybierz numer proxy: ").strip()
        if c.isdigit() and 1 <= int(c) <= len(proxies):
            return proxies[int(c) - 1]
        print("Zly numer, sprobuj ponownie.")


def main():
    proxies = load_proxies()
    up = choose(proxies)

    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind((LISTEN_HOST, LISTEN_PORT))
    except OSError as e:
        sys.exit(f"Nie moge zajac {LISTEN_HOST}:{LISTEN_PORT} -> {e}")
    srv.listen(100)

    print(f'\n{CYAN}>> Wybrano:{RESET} {up["name"]} ({up["country"]})')
    print(f'{CYAN}>> Proxy lokalne:{RESET} http://{LISTEN_HOST}:{LISTEN_PORT}  '
          f'(ustaw w przegladarce jako proxy HTTP)')
    print(f'{GRAY}>> Ctrl+C aby zatrzymac{RESET}\n')
    try:
        while True:
            client, _ = srv.accept()
            threading.Thread(target=handle, args=(client, up), daemon=True).start()
    except KeyboardInterrupt:
        print("\nZatrzymuje.")
    finally:
        srv.close()


if __name__ == "__main__":
    main()
