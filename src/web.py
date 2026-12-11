"""Tiny HTTP control panel + realtime status API for spa-icy."""

import socket

import config

try:
    import ujson as json
except ImportError:
    import json


def _load_index():
    try:
        with open("www/index.html", "rb") as fh:
            return fh.read()
    except OSError:
        return (
            b"<!DOCTYPE html><html><body>"
            b"<h1>spa-icy</h1>"
            b"<p>Missing www/index.html on the Pico. Redeploy with make deploy.</p>"
            b"</body></html>"
        )


def _content_length(header_text):
    for line in header_text.split("\r\n"):
        if line.lower().startswith("content-length:"):
            try:
                return int(line.split(":", 1)[1].strip())
            except (ValueError, IndexError):
                return 0
    return 0


def _read_request(client, chunk_limit=8192):
    """Read a full HTTP request (handles body split across multiple recv)."""
    buf = b""
    while b"\r\n\r\n" not in buf and len(buf) < chunk_limit:
        chunk = client.recv(1024)
        if not chunk:
            break
        buf += chunk
    if b"\r\n\r\n" not in buf:
        try:
            line = buf.decode().split("\r\n", 1)[0] if buf else ""
        except Exception:
            line = ""
        return line, ""
    head, body = buf.split(b"\r\n\r\n", 1)
    try:
        header_text = head.decode()
    except Exception:
        return "", ""
    line = header_text.split("\r\n", 1)[0] if header_text else ""
    need = _content_length(header_text)
    if need > chunk_limit:
        need = chunk_limit
    while len(body) < need:
        chunk = client.recv(min(1024, need - len(body)))
        if not chunk:
            break
        body += chunk
    if need:
        body = body[:need]
    try:
        body_text = body.decode()
    except Exception:
        body_text = ""
    return line, body_text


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
        self._sock.listen(5)
        self._sock.settimeout(0.05)
        print("HTTP on port", self.port)

    def poll(self):
        if self._sock is None:
            return
        # Browsers open several connections at once (page, favicon, status
        # polls). Drain a few per call so none sit in the backlog and get
        # dropped, which shows up as a blank / half-loaded page.
        for _ in range(12):
            try:
                client, _addr = self._sock.accept()
            except OSError:
                break
            self._serve(client)

    def _serve(self, client):
        try:
            client.settimeout(3)
            line, body = _read_request(client)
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
                elif path.startswith("/api/pwm/release"):
                    self._handle_pwm_release(client, body)
                elif path.startswith("/api/pwm"):
                    self._handle_pwm(client, body)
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
            elif path == "/" or path.startswith("/?") or path.startswith("/index"):
                if self._index is None:
                    self._index = _load_index()
                self._html(client, self._index)
            else:
                # favicon.ico etc. -- answer instantly instead of sending the page.
                client.send("HTTP/1.0 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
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

    def _handle_pwm(self, client, body):
        data = _json_body(body)
        if data is None or "axis" not in data or "pulse_us" not in data:
            self._json(client, {"ok": False, "error": "bad json"}, status="400 Bad Request")
            return
        try:
            pulse = self.toy.set_axis_pulse(data["axis"], float(data["pulse_us"]))
        except ValueError:
            self._json(client, {"ok": False, "error": "axis"}, status="400 Bad Request")
            return
        self._json(client, {"ok": True, "pulse_us": pulse})

    def _handle_pwm_release(self, client, body):
        data = _json_body(body) or {}
        if "axis" not in data:
            self._json(client, {"ok": False, "error": "bad json"}, status="400 Bad Request")
            return
        try:
            self.toy.release_axis(data["axis"])
        except ValueError:
            self._json(client, {"ok": False, "error": "axis"}, status="400 Bad Request")
            return
        self._json(client, {"ok": True})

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
            "Content-Length: {}\r\n"
            "Connection: close\r\n\r\n"
        ).format(len(body))
        client.send(headers)
        view = memoryview(body)
        offset = 0
        while offset < len(view):
            sent = client.send(view[offset : offset + 2048])
            if not sent:
                break
            offset += sent

    def _json(self, client, payload, status="200 OK"):
        body = json.dumps(payload)
        headers = (
            "HTTP/1.0 {}\r\n"
            "Content-Type: application/json\r\n"
            "Cache-Control: no-store\r\n"
            "Access-Control-Allow-Origin: *\r\n"
            "Content-Length: {}\r\n"
            "Connection: close\r\n\r\n"
        ).format(status, len(body))
        client.send(headers)
        client.send(body)

    def _redirect(self, client, location):
        client.send(
            "HTTP/1.0 303 See Other\r\n"
            "Location: {}\r\n"
            "Connection: close\r\n\r\n".format(location)
        )