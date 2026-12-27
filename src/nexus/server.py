"""Local-only HTTP dashboard and control API."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .store import SQLiteStore
from .world import World

class DashboardServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

class Handler(BaseHTTPRequestHandler):
    server_version = "NEXUS/0.2"

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, value: object) -> None:
        self._send(status, json.dumps(value).encode(), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            page = Path(__file__).with_name("dashboard.html").read_bytes()
            return self._send(200, page, "text/html; charset=utf-8")
        if path == "/api/state":
            with SQLiteStore(self.server.db_path) as store:
                world = store.load()
                if world is None:
                    return self._json(404, {"error": "No simulation found. Start one with the CLI."})
                agents = sorted(world.agents.values(), key=lambda a: a.id)
                return self._json(200, {
                    "summary": world.summary(),
                    "agents": [{
                        "id": a.id, "name": a.name, "occupation": a.occupation,
                        "goal": a.goal, "wealth": round(a.wealth, 2),
                        "energy": round(a.energy, 1), "wellbeing": round(a.wellbeing, 1),
                        "relationships": len(a.relationships),
                        "memories": a.memories[-3:],
                    } for a in agents],
                    "events": [{
                        "tick": e.tick, "kind": e.kind, "actor_id": e.actor_id,
                        "target_id": e.target_id, "description": e.description,
                        "value": e.value,
                    } for e in world.events[-30:]],
                })
        return self._json(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/tick":
            return self._json(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > 4096:
                return self._json(413, {"error": "Request too large"})
            payload = json.loads(self.rfile.read(length) or b"{}")
            ticks = int(payload.get("ticks", 1))
            if not 1 <= ticks <= 1000:
                return self._json(400, {"error": "ticks must be between 1 and 1000"})
        except (ValueError, TypeError, json.JSONDecodeError):
            return self._json(400, {"error": "Invalid JSON or tick count"})
        with SQLiteStore(self.server.db_path) as store:
            world = store.load()
            if world is None:
                return self._json(404, {"error": "No simulation found"})
            emitted = world.run(ticks)
            store.save(world)
            return self._json(200, {"advanced": ticks, "new_events": len(emitted), "summary": world.summary()})

    def log_message(self, fmt: str, *args: object) -> None:
        print("[NEXUS dashboard] " + (fmt % args))

def serve(db_path: str, host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Dashboard binds to localhost only; remote binding is disabled.")
    server = DashboardServer((host, port), Handler)
    server.db_path = db_path
    print(f"NEXUS dashboard: http://{host}:{port}")
    print("Local access only. Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping NEXUS dashboard.")
    finally:
        server.server_close()
