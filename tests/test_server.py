import json
import threading
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from nexus.server import Handler
from nexus.store import SQLiteStore
from nexus.world import World


@pytest.fixture
def dashboard(tmp_path):
    database = str(tmp_path / "world.db")
    with SQLiteStore(database) as store:
        store.save(World.seeded(12, seed=17))
    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.db_path = database
    server.society_lock = threading.RLock()
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}", database
    server.shutdown()
    server.server_close()
    thread.join(timeout=2)


def request_json(url, payload=None, raw=None):
    data = raw if raw is not None else (
        json.dumps(payload).encode() if payload is not None else None)
    request = Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=3) as response:
            return response.status, json.loads(response.read())
    except HTTPError as error:
        return error.code, json.loads(error.read())


def test_dashboard_state_endpoint(dashboard):
    base, _ = dashboard
    status, data = request_json(base + "/api/state")
    assert status == 200
    assert data["summary"]["population"] == 12
    assert len(data["agents"]) == 12
    assert "reputation" in data["agents"][0]


def test_dashboard_serves_html(dashboard):
    base, _ = dashboard
    with urlopen(base + "/", timeout=3) as response:
        body = response.read().decode()
        assert response.status == 200
        assert "NEXUS" in body


@pytest.mark.parametrize("raw", [b"{", b"[]", b"null", b'"text"', b"true"])
def test_dashboard_rejects_invalid_json_shapes(dashboard, raw):
    base, _ = dashboard
    status, data = request_json(base + "/api/tick", raw=raw)
    assert status == 400
    assert "error" in data


@pytest.mark.parametrize("ticks", [0, -1, 1001, True, 1.5, "2", None])
def test_dashboard_rejects_invalid_tick_values(dashboard, ticks):
    base, _ = dashboard
    status, data = request_json(base + "/api/tick", payload={"ticks": ticks})
    assert status == 400
    assert "integer" in data["error"]


def test_dashboard_advances_and_persists_world(dashboard):
    base, database = dashboard
    status, data = request_json(base + "/api/tick", payload={"ticks": 3})
    assert status == 200
    assert data["advanced"] == 3
    with SQLiteStore(database) as store:
        assert store.load().tick_count == 3


def test_concurrent_tick_requests_are_not_lost(dashboard):
    base, database = dashboard
    def advance(_):
        status, data = request_json(base + "/api/tick", payload={"ticks": 1})
        assert status == 200
        return data["advanced"]
    with ThreadPoolExecutor(max_workers=6) as pool:
        assert list(pool.map(advance, range(12))) == [1] * 12
    with SQLiteStore(database) as store:
        assert store.load().tick_count == 12


def test_dashboard_rejects_unknown_routes(dashboard):
    base, _ = dashboard
    status, data = request_json(base + "/missing")
    assert status == 404
    assert data["error"] == "Not found"
