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


def _split_request(raw):
    try:
        text = raw.decode()
    except Exception:
        return "", ""
    if "\r\n\r\n" not in text:
        line = text.split("\r\n", 1)[0] if text else ""
        return line, ""
    head, body = text.split("\r\n\r\n", 1)
    line = head.split("\r\n", 1)[0] if head else ""
    return line, body


def _json_body(body_text):
    if not body_text:
        return {}
    try:
        data = json.loads(body_text)
    except (ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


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
            req = client.recv(2048)
            line, body = _split_request(req)
            parts = line.split(" ")
            method = parts[0] if parts else "GET"
            path = parts[1] if len(parts) > 1 else "/"

            if method == "POST":
                if path.startswith("/api/aim"):
                    self._handle_aim(client, body)
                elif path.startswith("/api/bounds/set"):
                    self._handle_bounds_set(client, body)
                elif path.startswith("/api/bounds/reset"):
                    self.toy.reset_bounds()
                    self._json(client, {"ok": True, "bounds": self.toy.status()["bounds"]})
                elif path.startswith("/start"):
                    self.toy.start()
                    self.toy.laser.on()
                    self._redirect(client, "/")
                elif path.startswith("/stop"):
                    self.toy.stop()
                    self._redirect(client, "/")
                elif path.startswith("/laser"):
                    self.toy.laser.toggle()
                    self._redirect(client, "/")
                else:
                    self._json(client, {"ok": False, "error": "not found"}, status="404 Not Found")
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

    def _handle_aim(self, client, body):
        data = _json_body(body)
        if data is None or "x" not in data or "y" not in data:
            self._json(client, {"ok": False, "error": "bad json"}, status="400 Bad Request")
            return
        pan, tilt = self.toy.aim_at_canvas(float(data["x"]), float(data["y"]))
        self._json(
            client,
            {
                "ok": True,
                "pan": pan,
                "tilt": tilt,
                "running": self.toy.running,
            },
        )

    def _handle_bounds_set(self, client, body):
        data = _json_body(body)
        if data is None or "edge" not in data:
            self._json(client, {"ok": False, "error": "bad json"}, status="400 Bad Request")
            return
        try:
            self.toy.set_bound(data["edge"])
        except ValueError:
            self._json(client, {"ok": False, "error": "edge"}, status="400 Bad Request")
            return
        self._json(client, {"ok": True, "bounds": self.toy.status()["bounds"]})

    def _html(self, client, body):
        headers = (
            "HTTP/1.0 200 OK\r\n"
            "Content-Type: text/html; charset=utf-8\r\n"
            "Cache-Control: no-store\r\n"
            "Connection: close\r\n\r\n"
        )
        client.send(headers)
        view = memoryview(body.encode())
        offset = 0
        while offset < len(view):
            offset += client.send(view[offset : offset + 1024])

    def _json(self, client, payload, status="200 OK"):
        body = json.dumps(payload)
        headers = (
            "HTTP/1.0 {}\r\n"
            "Content-Type: application/json\r\n"
            "Cache-Control: no-store\r\n"
            "Access-Control-Allow-Origin: *\r\n"
            "Connection: close\r\n\r\n"
        ).format(status)
        client.send(headers)
        client.send(body)

    def _redirect(self, client, location):
        client.send(
            "HTTP/1.0 303 See Other\r\n"
            "Location: {}\r\n"
            "Connection: close\r\n\r\n".format(location)
        )