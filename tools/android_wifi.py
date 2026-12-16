import json
import socket
import threading
import time
import uuid

try:
    from zeroconf import ServiceBrowser, ServiceListener, Zeroconf
except ImportError:
    ServiceBrowser = None
    ServiceListener = None
    Zeroconf = None


SERVICE_TYPE = "_jarvis._tcp."
BUFFER_SIZE = 65536
CONNECT_TIMEOUT = 5
RESPONSE_TIMEOUT = 15
DEFAULT_ANDROID_IP = "10.254.68.179"
DEFAULT_ANDROID_PORT = 8765


class AndroidConnection:

    def __init__(self):
        self.sock = None
        self.connected = False

        self.lock = threading.RLock()
        self.writer_lock = threading.Lock()

        self.stop_event = threading.Event()
        self.connection_thread = None
        self.reader_thread = None

        self.pending = {}

        self.android_ip = None
        self.android_port = None

    # ========================================================
    # DISCOVERY
    # ========================================================

    def discover(self):
        if Zeroconf is None:
            return None, None

        result = {
            "ip": None,
            "port": None,
            "done": threading.Event(),
        }

        class Listener(ServiceListener):

            def add_service(self, zeroconf, service_type, name):
                self._resolve(zeroconf, service_type, name)

            def update_service(self, zeroconf, service_type, name):
                self._resolve(zeroconf, service_type, name)

            def remove_service(self, zeroconf, service_type, name):
                pass

            def _resolve(self, zeroconf, service_type, name):
                try:
                    # Only accept our Android companion.
                    if not name.startswith("JARVIS-Android"):
                        return

                    info = zeroconf.get_service_info(
                        service_type,
                        name,
                        timeout=2000,
                    )

                    if not info:
                        return

                    addresses = info.parsed_addresses()

                    if not addresses:
                        return

                    result["ip"] = addresses[0]
                    result["port"] = info.port
                    result["done"].set()

                except Exception:
                    pass

        try:
            zc = Zeroconf()

            browser = ServiceBrowser(
                zc,
                SERVICE_TYPE,
                Listener(),
            )

            result["done"].wait(3)

            try:
                browser.cancel()
            except Exception:
                pass

            zc.close()

        except Exception:
            return None, None

        return result["ip"], result["port"]

    # ========================================================
    # CONNECTION
    # ========================================================

    def connect(self):
        with self.lock:
            if self.connected and self.sock:
                return True

        ip, port = self.discover()

        if not ip or not port:
            ip = self.android_ip or DEFAULT_ANDROID_IP
            port = self.android_port or DEFAULT_ANDROID_PORT

            print(
                f"📱 NSD discovery unavailable; trying "
                f"{ip}:{port}"
            )

        return self.connect_to(ip, port)

    def connect_to(self, ip, port):
        try:
            print(
                f"📱 JARVIS Android found at {ip}:{port}"
            )

            sock = socket.create_connection(
                (ip, port),
                timeout=CONNECT_TIMEOUT,
            )

            sock.settimeout(None)

            with self.lock:
                old_sock = self.sock

                self.sock = sock
                self.connected = True
                self.android_ip = ip
                self.android_port = port

            # Close an old socket only after the new one is installed.
            if old_sock and old_sock is not sock:
                try:
                    old_sock.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass

                try:
                    old_sock.close()
                except Exception:
                    pass

            self.reader_thread = threading.Thread(
                target=self._reader_loop,
                daemon=True,
            )

            self.reader_thread.start()

            print(
                "🟢 JARVIS Android connection established!"
            )

            return True

        except OSError as e:
            print(
                f"❌ Android connection failed: {e}"
            )

            return False

    # ========================================================
    # READER
    # ========================================================

    def _reader_loop(self):
        buffer = b""

        with self.lock:
            active_sock = self.sock

        while not self.stop_event.is_set():

            with self.lock:
                if (
                    not self.connected
                    or self.sock is not active_sock
                ):
                    break

            try:
                data = active_sock.recv(BUFFER_SIZE)

                if not data:
                    break

                buffer += data

                while b"\n" in buffer:
                    raw, buffer = buffer.split(b"\n", 1)

                    line = raw.decode(
                        "utf-8",
                        errors="replace",
                    ).strip()

                    if line:
                        self._handle_frame(line)

            except OSError as e:
                if not self.stop_event.is_set():
                    print(
                        f"⚠️ Android connection lost: {e}"
                    )
                break

            except Exception as e:
                if not self.stop_event.is_set():
                    print(
                        f"⚠️ Android reader error: {e}"
                    )
                break

        # Only disconnect if this reader still owns
        # the active socket.
        with self.lock:
            still_current = self.sock is active_sock

        if still_current:
            self._handle_disconnect()

    # ========================================================
    # FRAME HANDLER
    # ========================================================

    def _handle_frame(self, line):
        try:
            frame = json.loads(line)
        except json.JSONDecodeError:
            print(
                f"⚠️ Android sent invalid JSON: {line}"
            )
            return

        if not isinstance(frame, dict):
            return

        frame_type = frame.get("type", "")
        request_id = frame.get("id", "")

        if frame_type == "response":
            with self.lock:
                pending = self.pending.get(request_id)

            if pending:
                pending["response"] = frame
                pending["event"].set()

            return

        if frame_type == "command":
            action = frame.get("action", "")
            params = frame.get("params", {})

            print(
                f"📱 Android command received: {action}"
            )

            # PC-side command execution can be connected here later.
            if request_id:
                self.send_response(
                    request_id=request_id,
                    target="pc",
                    success=True,
                    result={
                        "received": True,
                        "action": action,
                        "params": params,
                    },
                )

    # ========================================================
    # SEND FRAME
    # ========================================================

    def _send_frame(self, frame):
        with self.lock:
            if not self.connected or not self.sock:
                return False

            sock = self.sock

        data = (
            json.dumps(
                frame,
                separators=(",", ":"),
            )
            + "\n"
        ).encode("utf-8")

        try:
            with self.writer_lock:
                sock.sendall(data)

            return True

        except OSError as e:
            print(
                f"⚠️ Android write failed: {e}"
            )

            with self.lock:
                still_current = self.sock is sock

            if still_current:
                self._handle_disconnect()

            return False

    # ========================================================
    # SEND COMMAND
    # ========================================================

    def send_json(
        self,
        action,
        target="android",
        params=None,
        request_id=None,
    ):
        if params is None:
            params = {}

        request_id = request_id or str(uuid.uuid4())

        frame = {
            "type": "command",
            "id": request_id,
            "target": target,
            "action": action,
            "params": params,
        }

        pending = {
            "event": threading.Event(),
            "response": None,
        }

        with self.lock:
            if not self.connected or not self.sock:
                return None

            self.pending[request_id] = pending

        if not self._send_frame(frame):
            with self.lock:
                self.pending.pop(request_id, None)

            return None

        pending["event"].wait(RESPONSE_TIMEOUT)

        with self.lock:
            self.pending.pop(request_id, None)

        response = pending["response"]

        if response is None:
            return {
                "type": "response",
                "id": request_id,
                "success": False,
                "result": {
                    "error": "Android response timeout"
                },
            }

        return response

    # ========================================================
    # RESPONSE TO ANDROID
    # ========================================================

    def send_response(
        self,
        request_id,
        target="pc",
        success=True,
        result=None,
    ):
        if result is None:
            result = {}

        return self._send_frame({
            "type": "response",
            "id": request_id,
            "target": target,
            "success": success,
            "result": result,
        })

    # ========================================================
    # BACKWARD COMPATIBILITY
    # ========================================================

    def send(self, command):
        return self.send_json(
            action=command,
            target="android",
            params={},
        )

    # ========================================================
    # DISCONNECT
    # ========================================================

    def _handle_disconnect(self):
        with self.lock:
            sock = self.sock

            self.sock = None
            self.connected = False

            pending_items = list(self.pending.values())

        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except Exception:
                pass

            try:
                sock.close()
            except Exception:
                pass

        with self.lock:
            for pending in pending_items:
                pending["response"] = {
                    "type": "response",
                    "success": False,
                    "result": {
                        "error": "Android disconnected"
                    },
                }

                pending["event"].set()

    def disconnect(self):
        self._handle_disconnect()

    # ========================================================
    # AUTO CONNECTION
    # ========================================================

    def start(self):
        with self.lock:
            if (
                self.connection_thread
                and self.connection_thread.is_alive()
            ):
                return

            self.stop_event.clear()

            self.connection_thread = threading.Thread(
                target=self._connection_loop,
                daemon=True,
            )

            self.connection_thread.start()

    def _connection_loop(self):
        retry_delay = 5

        while not self.stop_event.is_set():

            with self.lock:
                already_connected = (
                    self.connected
                    and self.sock is not None
                )

            if already_connected:
                self.stop_event.wait(1)
                continue

            try:
                if self.connect():
                    retry_delay = 5

                    while not self.stop_event.is_set():
                        with self.lock:
                            alive = (
                                self.connected
                                and self.sock is not None
                            )

                        if not alive:
                            break

                        self.stop_event.wait(1)

                    continue

            except Exception as e:
                print(
                    f"⚠️ Android connection error: {e}"
                )

            self.stop_event.wait(retry_delay)
            retry_delay = min(
                retry_delay + 2,
                15,
            )

    def stop(self):
        self.stop_event.set()
        self.disconnect()

        thread = self.connection_thread

        if thread and thread.is_alive():
            thread.join(timeout=2)

        self.connection_thread = None


# ============================================================
# GLOBAL CONNECTION
# ============================================================

android_connection = AndroidConnection()


def start_android_connection():
    android_connection.start()


def stop_android_connection():
    android_connection.stop()


def android_connected():
    with android_connection.lock:
        return (
            android_connection.connected
            and android_connection.sock is not None
        )


def send_android_command(
    action,
    target="android",
    params=None,
):
    return android_connection.send_json(
        action=action,
        target=target,
        params=params,
    )


def send_android_json(
    action,
    target="android",
    params=None,
):
    return send_android_command(
        action=action,
        target=target,
        params=params,
    )


def test_connection():
    print("🔎 Searching for JARVIS Android...")

    if not android_connection.connect():
        print("❌ Android connection failed.")
        return False

    print("🟢 Android TCP connection established.")
    return True
