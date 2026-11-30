"""Shared by the fe-inspire tests: puts the skill's scripts on the path and serves a made-up API on this machine."""
import contextlib
import http.server
import io
import os
import subprocess
import sys
import threading

sys.dont_write_bytecode = True
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCRIPTS = os.path.join(ROOT, "skills", "fe-inspire", "scripts")
INSPIRE = os.path.join(SCRIPTS, "inspire.py")
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

from inspire_lib import colour, pinterest, samples  # noqa: E402
from inspire_lib.net import Http  # noqa: E402


def api(fake, **kwargs):
    kwargs.setdefault("sleep", lambda seconds: None)
    http = Http(allowed=[pinterest.API_HOST, pinterest.IMAGE_HOST], token=fake.token, token_hosts=[pinterest.API_HOST], transport=fake, **kwargs)
    return pinterest.Pinterest(http)


def swatches(parts, pin=0):
    return [{"lab": colour.rgb_to_oklab(rgb), "w": share, "pin": pin} for rgb, share in parts]


def work(label, parts=samples.WARM, source="folder", depth="pixels", owner=None):
    out = {"source": source, "label": label, "colours": swatches(parts), "depth": depth}
    if owner:
        out["owner"] = owner
    return out


def fake_decode(data):
    """Reads the hand-made test pictures without an image library."""
    parts = samples.DARK if data == samples.png(samples.DARK) else samples.WARM
    rgba = []
    for rgb, share in parts:
        rgba += (list(rgb) + [255]) * int(round(share * 400))
    return rgba, 700, 500


def fake_decode_file(path):
    with open(path, "rb") as handle:
        return fake_decode(handle.read())


@contextlib.contextmanager
def serve(fake):
    """The made-up API on 127.0.0.1. Yields its base address."""
    class Handler(http.server.BaseHTTPRequestHandler):
        def _answer(self, method):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else None
            heads = {key: value for key, value in self.headers.items()}
            status, out, data = fake(method, "http://127.0.0.1%s" % self.path, heads, body, 5, 0)
            self.send_response(status)
            for key, value in out.items():
                self.send_header(key, value)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path.startswith("/redirect"):
                self.send_response(302)
                self.send_header("Location", "http://127.0.0.1:1/elsewhere")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self._answer("GET")

        def do_POST(self):
            self._answer("POST")

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield "http://127.0.0.1:%d/v5" % server.server_address[1]
    finally:
        server.shutdown()
        server.server_close()


def run(args, cwd=None, env=None, stdin=None):
    """Runs inspire.py the way an agent does. Returns (exit code, everything it printed)."""
    full = {k: v for k, v in os.environ.items() if not k.startswith("PINTEREST_") and not k.startswith("FE_INSPIRE_")}
    full["FE_INSPIRE_TOKEN_FILE"] = os.path.join(cwd or os.getcwd(), "no-such-token.json")
    full["FE_SCAN_STAMP"] = "2026-01-02"
    full.update(env or {})
    done = subprocess.run([sys.executable, INSPIRE] + list(args), cwd=cwd, env=full, input=stdin, capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout + done.stderr


def captured(function, *args, **kwargs):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = function(*args, **kwargs)
    return result, out.getvalue()
