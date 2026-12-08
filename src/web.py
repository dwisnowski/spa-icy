"""Tiny HTTP control panel + realtime status API for spa-icy."""

import socket

import config

try:
    import ujson as json
except ImportError:
    import json


def _load_index():
    try:
        with open("www/index.html") as fh:
            return fh.read()
    except OSError:
        return (
            "<!DOCTYPE html><html><body>"
            "<h1>spa-icy</h1>"
            "<p>Missing www/index.html on the Pico. Redeploy with make deploy.</p>"
            "</body></html>"
        )


class WebServer:
    def __init__(self, toy, port=config.HTTP_PORT):
        self.toy = toy
        self.port = port
        self._sock = None
        self._index = None

    def start(self):
        addr = socket.getaddrinfo("0.0.0.0", self.port)[0][-1]
        self._sock = socket.socket()
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(addr)
        self._sock.listen(2)
        self._sock.settimeout(0.05)
        print("HTTP on port", self.port)

    def poll(self):
        if self._sock is None:
            return
        try:
            client, _ = self._sock.accept()
        except OSError:
            return

        try:
            client.settimeout(1)
            req = client.recv(1024)
            try:
                text = req.decode()
            except Exception:
                text = ""
            line = text.split("\r\n", 1)[0] if text else ""
            parts = line.split(" ")
            method = parts[0] if parts else "GET"
            path = parts[1] if len(parts) > 1 else "/"

            if method == "POST":
                if path.startswith("/start"):
                    self.toy.start()
                    self.toy.laser.on()
                elif path.startswith("/stop"):
                    self.toy.stop()
                elif path.startswith("/laser"):
                    self.toy.laser.toggle()
                self._redirect(client, "/")
            elif path.startswith("/api/status"):
                self._json(client, self.toy.status())
            else:
                if self._index is None:
                    self._index = _load_index()
                self._html(client, self._index)
        except Exception as exc:
            print("HTTP error:", exc)
        finally:
            try:
                client.close()
            except Exception:
                pass

    def _html(self, client, body):
        headers = (
            "HTTP/1.0 200 OK\r\n"
            "Content-Type: text/html; charset=utf-8\r\n"
            "Cache-Control: no-store\r\n"
            "Connection: close\r\n\r\n"
        )
        client.send(headers)
        # MicroPython may need chunked sends for large pages.
        view = memoryview(body.encode())
        offset = 0
        while offset < len(view):
            offset += client.send(view[offset : offset + 1024])

    def _json(self, client, payload):
        body = json.dumps(payload)
        headers = (
            "HTTP/1.0 200 OK\r\n"
            "Content-Type: application/json\r\n"
            "Cache-Control: no-store\r\n"
            "Access-Control-Allow-Origin: *\r\n"
            "Connection: close\r\n\r\n"
        )
        client.send(headers)
        client.send(body)

    def _redirect(self, client, location):
        client.send(
            "HTTP/1.0 303 See Other\r\n"
            "Location: {}\r\n"
            "Connection: close\r\n\r\n".format(location)
        )
