"""Local-only dashboard server with serialized state mutations."""
from __future__ import annotations
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .store import SQLiteStore
from .factions import discover_factions

class Handler(BaseHTTPRequestHandler):
    def send_body(self, code: int, body: bytes, kind: str) -> None:
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, code: int, data: dict) -> None:
        self.send_body(code, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/":
            return self.send_body(200, Path(__file__).with_name("dashboard.html").read_bytes(),
                                  "text/html; charset=utf-8")
        if path != "/api/state":
            return self.send_json(404, {"error": "Not found"})
        with self.server.society_lock:
            with SQLiteStore(self.server.db_path) as db:
                world = db.load()
                if world is None:
                    return self.send_json(404, {"error": "No simulation. Run nexus run first."})
                return self.send_json(200, {
                    "summary": world.summary(),
                    "agents": [{
                        "id": a.id, "name": a.name, "occupation": a.occupation, "goal": a.goal,
                        "wealth": round(a.wealth, 2), "energy": round(a.energy, 1),
                        "wellbeing": round(a.wellbeing, 1), "reputation": round(a.reputation, 1),
                        "relationships": len(a.relationships)
                    } for a in sorted(world.agents.values(), key=lambda x: x.id)],
                    "events": [{"tick": e.tick, "kind": e.kind, "description": e.description,
                                "value": e.value} for e in world.events[-30:]],
                    "factions": [{
                        "id": faction.id, "name": faction.name,
                        "members": len(faction.member_ids), "cohesion": faction.cohesion,
                        "average_reputation": faction.average_reputation,
                        "shared_goal": faction.shared_goal
                    } for faction in discover_factions(world)]
                })

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/tick":
            return self.send_json(404, {"error": "Not found"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > 4096:
                return self.send_json(413, {"error": "Request size must be 0..4096 bytes"})
            payload = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(payload, dict):
                return self.send_json(400, {"error": "JSON body must be an object"})
            ticks = payload.get("ticks", 1)
            if type(ticks) is not int or not 1 <= ticks <= 1000:
                return self.send_json(400, {"error": "ticks must be an integer from 1 to 1000"})
        except (ValueError, TypeError, UnicodeDecodeError, json.JSONDecodeError):
            return self.send_json(400, {"error": "Invalid request"})
        # Serialize load-run-save to prevent lost updates between browser clients.
        with self.server.society_lock:
            with SQLiteStore(self.server.db_path) as db:
                world = db.load()
                if world is None:
                    return self.send_json(404, {"error": "No simulation"})
                events = world.run(ticks)
                db.save(world)
                return self.send_json(200, {"advanced": ticks, "new_events": len(events),
                                            "summary": world.summary()})

    def log_message(self, fmt: str, *args: object) -> None:
        print("[NEXUS] " + (fmt % args))


def serve(db_path: str, host: str = "127.0.0.1", port: int = 8765) -> None:
    if host not in {"127.0.0.1", "localhost", "::1"}:
        raise ValueError("Dashboard is localhost-only.")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError("Port must be an integer from 1 to 65535.")
    server = ThreadingHTTPServer((host, port), Handler)
    server.db_path = db_path
    server.society_lock = threading.RLock()
    print(f"NEXUS dashboard: http://{host}:{port} (localhost only)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping NEXUS.")
    finally:
        server.server_close()
