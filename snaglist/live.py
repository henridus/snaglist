"""Who is at work right now, and a page that shows it while it happens. It listens on this computer only."""
import json
import re
import time
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

TICKET = re.compile(r"(.+?)-(?:(\d+)-)?(work|review|drill|opinion|decision)(?:-2|-again)*")


def _file(root, name, ticket):
    return Path(root) / ".now" / f"{ticket}.{name}.json"


def wait(root, name, ticket):
    """A person has to carry this message. It stays on the map until the answer is there."""
    _write(root, name, ticket, None)


def _write(root, name, ticket, most):
    p = _file(root, name, ticket)
    p.parent.mkdir(exist_ok=True)
    p.write_text(json.dumps({"who": name, "ticket": ticket, "since": time.time(), "most": most}), "utf-8")


def gone(root, name, ticket):
    _file(root, name, ticket).unlink(missing_ok=True)


@contextmanager
def busy(root, name, ticket, most):
    _write(root, name, ticket, most)
    try:
        yield
    finally:
        gone(root, name, ticket)


def now(root):
    """What each member is doing. A call that outlived its own time limit was killed, so it is not believed."""
    out, d = [], Path(root) / ".now"
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        try:
            x = json.loads(p.read_text("utf-8"))
        except (ValueError, OSError):  # being written, or just finished
            continue
        if x["most"] and time.time() - x["since"] > x["most"] + 5:
            continue
        m = TICKET.fullmatch(x["ticket"])
        out.append({"who": x["who"], "since": x["since"], "person": x["most"] is None,
                    "job": m[1] if m else "", "round": int(m[2] or 0) if m else 0,
                    "doing": m[3] if m else "take" if x["ticket"].startswith("take-") else x["ticket"]})
    return out


def server(root, port):
    from . import page

    class Page(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Host", "").rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"):
                return self.send_error(403)  # another site, pretending to be this computer
            try:
                if self.path.split("?")[0] == "/":
                    body, kind = page.render(root, live=True), "text/html"
                elif self.path == "/data.json":
                    body, kind = json.dumps(page.data(root), ensure_ascii=False), "application/json"
                else:
                    return self.send_error(404)
            except (ValueError, OSError, KeyError) as e:  # a file caught half written: the page asks again in a second
                return self.send_error(503, type(e).__name__)
            self.send_response(200)
            self.send_header("Content-Type", kind + "; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body.encode("utf-8"))

        def log_message(self, *_):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Page)
