"""Local-only dashboard server."""
from __future__ import annotations
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
from .store import SQLiteStore

class Handler(BaseHTTPRequestHandler):
    def send_body(self, code, body, kind):
        self.send_response(code); self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store")
        self.end_headers(); self.wfile.write(body)
    def send_json(self, code, data):
        self.send_body(code, json.dumps(data).encode(), "application/json; charset=utf-8")
    def do_GET(self):
        if urlparse(self.path).path == "/":
            return self.send_body(200, Path(__file__).with_name("dashboard.html").read_bytes(), "text/html; charset=utf-8")
        if urlparse(self.path).path != "/api/state":
            return self.send_json(404, {"error":"Not found"})
        with SQLiteStore(self.server.db_path) as db:
            w=db.load()
            if w is None: return self.send_json(404, {"error":"No simulation. Run nexus run first."})
            return self.send_json(200, {
                "summary":w.summary(),
                "agents":[{"id":a.id,"name":a.name,"occupation":a.occupation,"goal":a.goal,
                    "wealth":round(a.wealth,2),"energy":round(a.energy,1),"wellbeing":round(a.wellbeing,1),
                    "relationships":len(a.relationships)} for a in sorted(w.agents.values(),key=lambda x:x.id)],
                "events":[{"tick":e.tick,"kind":e.kind,"description":e.description,"value":e.value} for e in w.events[-30:]]
            })
    def do_POST(self):
        if urlparse(self.path).path != "/api/tick": return self.send_json(404,{"error":"Not found"})
        try:
            n=int(self.headers.get("Content-Length","0"))
            if n>4096: return self.send_json(413,{"error":"Request too large"})
            ticks=int(json.loads(self.rfile.read(n) or b"{}").get("ticks",1))
            if not 1<=ticks<=1000: return self.send_json(400,{"error":"ticks must be 1..1000"})
        except (ValueError,TypeError,json.JSONDecodeError): return self.send_json(400,{"error":"Invalid request"})
        with SQLiteStore(self.server.db_path) as db:
            w=db.load()
            if w is None: return self.send_json(404,{"error":"No simulation"})
            events=w.run(ticks); db.save(w)
            return self.send_json(200,{"advanced":ticks,"new_events":len(events),"summary":w.summary()})
    def log_message(self, fmt, *args): print("[NEXUS] "+(fmt%args))

def serve(db_path, host="127.0.0.1", port=8765):
    if host not in {"127.0.0.1","localhost","::1"}: raise ValueError("Dashboard is localhost-only.")
    server=ThreadingHTTPServer((host,port),Handler); server.db_path=db_path
    print(f"NEXUS dashboard: http://{host}:{port} (localhost only)")
    try: server.serve_forever()
    except KeyboardInterrupt: print("\nStopping NEXUS.")
    finally: server.server_close()
