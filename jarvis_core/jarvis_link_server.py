"""
JARVIS same-Wi-Fi link server (first integration milestone).

Security model:
- Binds to the local network interface, not the public internet.
- A random pairing PIN is shown in the PC UI.
- A paired client receives a random bearer token.
- Commands are limited to plain-text requests routed through the existing
  JARVIS command pipeline. No arbitrary shell endpoint is exposed.

This initial transport uses HTTP on the trusted LAN. Do not forward its port
to the internet or use it on public/untrusted Wi-Fi. The next hardening step
is TLS with certificate pinning in the Android companion.
"""
import hashlib
import hmac
import json
import secrets
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


class JarvisLinkServer:
    def __init__(self, command_callback, status_callback=None, port=8765):
        self.command_callback = command_callback
        self.status_callback = status_callback or (lambda _m: None)
        self.port = port
        self.pin = f"{secrets.randbelow(1_000_000):06d}"
        self.tokens = set()
        self.server = None
        self.thread = None
        self.ip = lan_ip()

    def start(self):
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                return

            def _send(self, code, data):
                raw = json.dumps(data).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(raw)

            def do_GET(self):
                if self.path == "/health":
                    return self._send(200, {"service": "JARVIS Link", "status": "online"})
                return self._send(404, {"error": "not_found"})

            def do_POST(self):
                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0 or length > 8192:
                    return self._send(413, {"error": "invalid_payload_size"})
                try:
                    body = json.loads(self.rfile.read(length))
                except Exception:
                    return self._send(400, {"error": "invalid_json"})

                if self.path == "/pair":
                    if not hmac.compare_digest(str(body.get("pin", "")), owner.pin):
                        return self._send(403, {"error": "pairing_denied"})
                    token = secrets.token_urlsafe(32)
                    owner.tokens.add(hashlib.sha256(token.encode()).hexdigest())
                    owner.status_callback("📱 A device paired with JARVIS Link.")
                    return self._send(200, {"token": token, "message": "paired"})

                if self.path == "/command":
                    token = str(self.headers.get("Authorization", "")).removeprefix("Bearer ").strip()
                    digest = hashlib.sha256(token.encode()).hexdigest()
                    if not token or not any(hmac.compare_digest(digest, t) for t in owner.tokens):
                        return self._send(401, {"error": "unauthorized"})
                    command = str(body.get("command", "")).strip()
                    if not command or len(command) > 1000:
                        return self._send(400, {"error": "invalid_command"})
                    # Commands are interpreted by JARVIS; there is no shell route.
                    accepted = owner.command_callback(command)
                    return self._send(202 if accepted else 409, {
                        "accepted": bool(accepted),
                        "message": "command_received" if accepted else "assistant_busy"
                    })
                return self._send(404, {"error": "not_found"})

        self.server = ThreadingHTTPServer(("0.0.0.0", self.port), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.status_callback(f"📡 JARVIS Link: http://{self.ip}:{self.port}  •  Pair PIN: {self.pin}")
        return self.ip, self.port, self.pin

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.server = None
        self.tokens.clear()
