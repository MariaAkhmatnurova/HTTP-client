import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _handle(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length).decode()
        extra = []
        code = 200
        if self.path == "/echo":
            out = json.dumps({
                "method": self.command, "body": body,
                "headers": {k.lower(): v for k, v in self.headers.items()}})
        elif self.path == "/set-cookie":
            extra.append(("Set-Cookie", "sid=abc; Path=/"))
            out = "ok"
        elif self.path == "/whoami":
            out = self.headers.get("Cookie", "")
        elif self.path == "/slow":
            time.sleep(0.5)
            out = "late"
        else:
            code, out = 404, "nope"
        data = out.encode()
        try:
            self.send_response(code)
            self.send_header("Content-Length", str(len(data)))
            for k, v in extra:
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(data)
        except OSError:
            pass

    do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = do_HEAD = _handle


@pytest.fixture
def server():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()
