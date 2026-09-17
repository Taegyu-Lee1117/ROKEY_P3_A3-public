"""진짜 uvicorn 을 띄워서 시험한다.

**왜 따로 있나:** TestClient 는 자체 WebSocket 구현을 써서, uvicorn 에 ws 라이브러리가
없어도 WS 테스트가 통과한다. 실제로 프론트는 `/ws` 404 로 막혔는데 테스트는 전부 초록이었다.
그 구멍을 막는 것이 이 파일의 유일한 목적이다 — 여기서는 프로세스를 띄워 밖에서 두드린다.
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

# requirements.txt 에 들어 있으므로 없으면 **건너뛰지 말고 실패해야 한다.**
# importorskip 을 쓰면 라이브러리가 빠졌을 때 조용히 skip 되어, 막으려던 버그를 또 놓친다.
import websockets.sync.client as ws_client

ROOT = Path(__file__).resolve().parents[1]
BOOT_TIMEOUT_S = 30.0


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def live_server():
    port = free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "app.main", "--mock", "--speed", "30",
         "--allow-commands", "--port", str(port)],
        cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    base = f"http://127.0.0.1:{port}"
    deadline = time.time() + BOOT_TIMEOUT_S
    while time.time() < deadline:
        if proc.poll() is not None:
            pytest.fail(f"서버가 떠보지도 못하고 죽었다:\n{proc.stdout.read()}")
        try:
            urllib.request.urlopen(base + "/api/snapshot", timeout=2).read()
            break
        except Exception:
            time.sleep(0.2)
    else:
        proc.kill()
        pytest.fail("서버가 시간 안에 안 떴다")
    try:
        yield base, port
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()


def get_json(base: str, path: str):
    with urllib.request.urlopen(base + path, timeout=5) as r:
        return json.load(r)


def test_the_real_server_answers_rest(live_server):
    base, _ = live_server
    assert get_json(base, "/api/snapshot")["mode"] == "mock"


def test_websocket_actually_upgrades_on_a_real_server(live_server):
    """uvicorn 에 ws 라이브러리가 없으면 여기서 잡힌다 — TestClient 로는 못 잡는다."""
    _, port = live_server
    with ws_client.connect(f"ws://127.0.0.1:{port}/ws", open_timeout=10) as ws:
        first = json.loads(ws.recv(timeout=10))
    assert first["type"] == "hello"
    assert set(first) == {"type", "seq", "server_time", "data"}
    assert "server_run_id" in first["data"]


def test_websocket_pushes_updates_while_the_fixture_plays(live_server):
    _, port = live_server
    seen = []
    with ws_client.connect(f"ws://127.0.0.1:{port}/ws", open_timeout=10) as ws:
        deadline = time.time() + 20
        while time.time() < deadline and len(seen) < 3:
            try:
                seen.append(json.loads(ws.recv(timeout=5))["type"])
            except TimeoutError:
                break
    assert seen[0] == "hello"
    assert "snapshot" in seen[1:], f"재생 중인데 push 가 안 왔다: {seen}"


def test_cors_header_is_present_for_a_cross_origin_dev_page(live_server):
    base, _ = live_server
    req = urllib.request.Request(base + "/api/snapshot",
                                 headers={"Origin": "http://127.0.0.1:8765"})
    with urllib.request.urlopen(req, timeout=5) as r:
        assert r.headers.get("access-control-allow-origin") == "*"


def test_order_pool_is_served_by_the_real_server(live_server):
    base, _ = live_server
    body = get_json(base, "/api/order_pool")
    assert body["source"] == "repo_default"
    assert all(set(o) == {"order_id", "patient_id", "item_id", "bed", "mode",
                          "mode_value", "used"} for o in body["orders"])
    assert body["problems"] == []


def test_the_socket_keeps_talking_even_when_nothing_changes(live_server):
    """조용한 것과 죽은 것을 클라이언트가 구분할 수 있어야 한다.

    변화 때만 보내면 보충 대기처럼 조용한 구간이 10 s 넘게 이어지고,
    화면은 그것을 '갱신이 멎었다' 와 구별할 수 없다.
    """
    _, port = live_server
    got = []
    with ws_client.connect(f"ws://127.0.0.1:{port}/ws", open_timeout=10) as ws:
        deadline = time.time() + 4.0
        while time.time() < deadline:
            try:
                got.append(time.time())
                json.loads(ws.recv(timeout=2.5))
            except TimeoutError:
                break
    assert len(got) >= 3, f"4 초 동안 {len(got)}건밖에 안 왔다 — 유휴 push 가 없다"
    gaps = [b - a for a, b in zip(got, got[1:], strict=False)]
    assert max(gaps) < 2.0, f"가장 긴 침묵이 {max(gaps):.1f} s — 1 s 주기가 안 지켜졌다"
