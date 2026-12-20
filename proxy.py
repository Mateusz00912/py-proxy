#!/usr/bin/env python3
"""Lekki serwer proxy HTTP/HTTPS w czystym Pythonie (tylko biblioteka standardowa).

Obsługuje zwykły HTTP oraz HTTPS (metoda CONNECT). Ustaw go w przeglądarce
jako proxy HTTP albo testuj przez:  curl -x http://127.0.0.1:8899 https://ifconfig.me
"""
import argparse
import select
import socket
import sys
import threading
from urllib.parse import urlparse


def pipe(a, b):
    """Przekazuj dane w obie strony między dwoma gniazdami, aż któreś się zamknie."""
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


def handle(client, verbose):
    remote = None
    try:
        req = client.recv(65535)
        if not req:
            return
        method, target = req.split(b" ", 2)[:2]
        if method == b"CONNECT":                       # HTTPS
            host, _, port = target.partition(b":")
            remote = socket.create_connection((host.decode(), int(port or 443)))
            client.sendall(b"HTTP/1.1 200 Connection established\r\n\r\n")
        else:                                          # zwykły HTTP
            u = urlparse(target)
            remote = socket.create_connection((u.hostname, u.port or 80))
            remote.sendall(req)
        if verbose:
            print(f"  -> {method.decode(errors='replace')} {target.decode(errors='replace')}")
        pipe(client, remote)
    except Exception as e:
        if verbose:
            print(f"  !! {e}")
    finally:
        client.close()
        if remote:
            remote.close()


def main():
    p = argparse.ArgumentParser(description="Lekki serwer proxy HTTP/HTTPS w Pythonie.")
    p.add_argument("--host", default="127.0.0.1",
                   help="adres nasłuchu (0.0.0.0 = dostępny z zewnątrz; domyślnie tylko lokalnie)")
    p.add_argument("--port", type=int, default=8899, help="port nasłuchu (domyślnie 8899)")
    p.add_argument("-v", "--verbose", action="store_true", help="loguj każde połączenie")
    args = p.parse_args()

    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        srv.bind((args.host, args.port))
    except OSError as e:
        sys.exit(f"Nie mogę zająć {args.host}:{args.port} -> {e}\n"
                 f"Spróbuj innego portu: python proxy.py --port 5555")
    srv.listen(100)
    print(f"Proxy działa na {args.host}:{args.port}  (Ctrl+C aby zatrzymać)")

    try:
        while True:
            client, addr = srv.accept()
            if args.verbose:
                print(f"[+] {addr[0]}:{addr[1]}")
            threading.Thread(target=handle, args=(client, args.verbose), daemon=True).start()
    except KeyboardInterrupt:
        print("\nZatrzymuję proxy.")
    finally:
        srv.close()


if __name__ == "__main__":
    main()
