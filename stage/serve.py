"""Serve the 3D stage with live injection: the jury picks an event, the simulated day is computed again with it, and the
frozen detector decides. The page opened from disk stays the replay alone; this adds the one thing it cannot do.

  python stage/serve.py [--port 8601] [--no-open]      then http://127.0.0.1:8601 (it opens in the browser)

Nothing is re-implemented here: the events are checked and run by shahid.live (the engine of the console's "Live
injection"), and the day is exported by stage/export.py like the stored ones. The detector reads the observed and context
tables only; it is never told what was injected. SIMULATED, computed on demand, not real-time data and not a measurement.
The day goes to ui/live/ (git-ignored), where the console finds it too; results/ is never written (I7).

This machine only (127.0.0.1). One computation at a time. The grid files are read once and kept in memory: the same day,
computed faster (tests/test_stage_live.py holds the two equal).
"""
import argparse
import copy
import functools
import importlib.util
import json
import os
import sys
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "stage" / "dist" / "shahid-stage.html"
MAX_BODY = 10_000
FAILED = ("The live day could not be computed. The stored days are unchanged: pick another event, or open a stored day.")
BUSY = "Another injection is still being computed. Try again in a few seconds."
lock = threading.Lock()


def engine():
    """(shahid.live, stage/export.py), imported on first use: they load the simulator."""
    sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "stage")) if p not in sys.path]
    import export

    from shahid import live, world
    if not hasattr(world.load_grid, "kept"):  # the simulator reads the same grid files two or three times per day
        once = functools.lru_cache(4)(world.load_grid)
        world.load_grid = lambda code: copy.deepcopy(once(code))  # a copy each time: the simulator changes the grid it gets
        world.load_grid.kept = once
    return live, export


def limits():
    """What may be injected, as the engine states it: the page types none of these in."""
    live, _ = engine()
    k, last, _ = live.detector_limits()
    return {"min_steps": k, "max_steps": live.MAX_DURATION, "last_start": last, "max_events": live.MAX_EVENTS}


def inject(base, events):
    """The day with the injected events, in the form of the stored days of the page. ValueError: a plain sentence."""
    live, export = engine()
    live.validate(base, events)
    live.run(base, events, out=export.state.LIVE)
    day = export.export(live.NAME)
    return {**day, "injected": export.state.spec(live.NAME)["injected"], "base": base}


class Handler(BaseHTTPRequestHandler):
    server_version = "shahid-stage"

    def reply(self, code, body, kind="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body, separators=(",", ":")).encode("utf8")
        self.send_response(code)
        self.send_header("Content-Type", f"{kind}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def local(self):
        """Only this machine's own page: another site open in the browser can neither read nor start anything."""
        port = self.server.server_address[1]
        hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in hosts and (origin is None or origin in {f"http://{h}" for h in hosts})

    def do_GET(self):
        if not self.local():
            return self.reply(403, {"error": "this machine only"})
        if self.path.split("?")[0] not in ("/", "/index.html"):
            return self.reply(404, {"error": "not found"})
        html = PAGE.read_text(encoding="utf8")  # read each time: a rebuilt page shows on reload
        tag = json.dumps(limits()).replace('"', "&quot;")
        return self.reply(200, html.replace('<html lang="en">', f'<html lang="en" data-live="{tag}">', 1).encode("utf8"), "text/html")

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", 0))
        except ValueError:
            size = 0
        # read before any refusal: Windows resets a connection that is closed with unread data
        body = self.rfile.read(size) if 0 < size <= MAX_BODY else b""
        if not self.local() or self.headers.get("Content-Type", "").split(";")[0] != "application/json":
            return self.reply(403, {"error": "this machine only"})
        if self.path != "/api/inject":
            return self.reply(404, {"error": "not found"})
        try:
            q = json.loads(body)  # an empty body (none sent, or too large) is a ValueError too
            base, events = q["base"], q["events"]
            if not isinstance(base, str) or not isinstance(events, list) or not all(isinstance(e, dict) for e in events):
                raise ValueError
        except (ValueError, KeyError, TypeError):
            return self.reply(400, {"error": "the request cannot be read"})
        if not lock.acquire(timeout=60):  # also waits for the warm-up
            return self.reply(409, {"error": BUSY})
        try:
            t = time.time()
            day = inject(base, events)
            print(f"{time.strftime('%H:%M:%S')} {'; '.join(day['shows'][:-1])}: {time.time() - t:.1f} s", flush=True)
            return self.reply(200, day)
        except ValueError as err:  # shahid.live.validate: a sentence a presenter can act on
            s = str(err)
            return self.reply(422, {"error": s[:1].upper() + s[1:].rstrip(".") + "."})
        except Exception:  # noqa: BLE001  no traceback on the projector; it goes to the terminal, never lost
            traceback.print_exc()
            return self.reply(500, {"error": FAILED})
        finally:
            lock.release()

    def log_message(self, *a):  # the one line per injection above is enough
        pass


def warm():
    """One throwaway day before the first visitor: imports, grid files and the compiled power flow are then in memory."""
    import tempfile
    with lock, tempfile.TemporaryDirectory() as d:
        t = time.time()
        try:
            live, _ = engine()
            live.run("calm", [live.parse("outage:feeder=1@12:00+4")], out=d)
            print(f"ready for live injection ({time.time() - t:.0f} s)", flush=True)
        except Exception:  # noqa: BLE001  the stored days must stay usable
            traceback.print_exc()
            print("the live injection does not work (see above); the stored days do", flush=True)


class Server(ThreadingHTTPServer):
    allow_reuse_address = False  # on Windows it would let two servers share the port, and the older one answer


def serve(port):
    os.chdir(ROOT)  # the simulator's cache and configs are relative to the repository
    os.environ.setdefault("SHAHID_SERIAL", "1")  # in this process, already warm: faster here than starting others
    return Server(("127.0.0.1", port), Handler)


def main():
    o = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    o.add_argument("--port", type=int, default=8601)
    o.add_argument("--no-open", action="store_true", help="do not open the browser")
    o = o.parse_args()
    if importlib.util.find_spec("pandapower") is None:
        sys.exit(f"{sys.executable} has no simulator packages: run this with the project's environment (README.md, quickstart)")
    if not PAGE.exists():
        sys.exit("the page is not built: python stage/export.py, then node stage/build.mjs (stage/README.md)")
    try:
        srv = serve(o.port)
    except OSError as e:
        sys.exit(f"port {o.port} is not free ({e.strerror}): close the other one, or add --port {o.port + 1}")
    url = f"http://127.0.0.1:{srv.server_address[1]}/"
    print(f"SHAHID stage with live injection: {url}   (Ctrl+C stops it)\nloading the simulator...", flush=True)
    threading.Thread(target=warm, daemon=True).start()
    if not o.no_open:
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
