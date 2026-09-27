"""감속기 속도 제한 → snapshot.signals.speed_limit·WS `speed_limit`(api.md §1.9). ROS 없이 돈다."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.ros_convert import speed_limit_to_dict
from app.ros_spec import apply_update, subscriptions
from app.state import WorldState

NOW = datetime(2026, 9, 27, 9, 0, 0, tzinfo=timezone.utc)


def msg(value, percentage=True, sec=12):
    return SimpleNamespace(speed_limit=value, percentage=percentage,
                           header=SimpleNamespace(stamp=SimpleNamespace(sec=sec, nanosec=0)))


@pytest.mark.parametrize("value,percentage,pct,reason", [
    (50.0, True, 50.0, None),              # 근접 감속
    (100.0, True, 100.0, None),
    (0.0, True, 100.0, None),              # Nav2 에서 0 은 "제한 없음"
    (1.0, True, 1.0, "obstacle_ahead"),    # 감속기 정지 규칙(STOP_PERCENT)
    (0.5, False, None, None),              # m/s 로 온 값 — 비율을 모른다
])
def test_the_limit_is_read_as_a_percentage_and_a_stop_reason(value, percentage, pct, reason):
    out = speed_limit_to_dict(msg(value, percentage))
    assert (out["speed_limit_pct"], out["stop_reason"], out["stamp"]) == (pct, reason, 12.0)


def test_the_topic_is_subscribed_like_the_governor_publishes_it():
    row = {s.topic: s for s in subscriptions("amr_1")}["/amr_1/speed_limit"]
    assert (row.kind, row.msg, row.qos, row.depth) == ("speed_limit", "SpeedLimit", "latched_qos", 1)


def test_the_snapshot_has_no_key_until_a_limit_arrives_then_goes_stale_after_3_s():
    state = WorldState()
    assert "speed_limit" not in state.snapshot(NOW)["signals"]
    apply_update(state, "speed_limit", speed_limit_to_dict(msg(1.0)), NOW)
    view = state.snapshot(NOW + timedelta(seconds=2))["signals"]["speed_limit"]
    assert view == {"speed_limit_pct": 1.0, "stop_reason": "obstacle_ahead",
                    "wall": "2026-09-27T09:00:00.000Z", "age_wall_s": 2.0, "stale": False}
    assert state.snapshot(NOW + timedelta(seconds=3.5))["signals"]["speed_limit"]["stale"] is True


def test_a_quiet_speed_limit_does_not_raise_status_stale():
    state = WorldState()
    apply_update(state, "speed_limit", speed_limit_to_dict(msg(50.0)), NOW)
    alarms = state.snapshot(NOW + timedelta(seconds=10))["alarms"]
    assert not [a for a in alarms if a["kind"] == "STATUS_STALE"]


def test_the_socket_sends_speed_limit_only_when_it_changes():
    app = create_app(mock=True, autostart=False)
    state, hub = app.state.world, app.state.hub
    client = TestClient(app)
    with client, client.websocket_connect("/ws") as ws:
        assert ws.receive_json()["type"] == "hello"
        apply_update(state, "speed_limit", speed_limit_to_dict(msg(50.0)), datetime.now(timezone.utc))
        hub.mark_dirty()
        kinds = [ws.receive_json() for _ in range(3)]
        sent = [m for m in kinds if m["type"] == "speed_limit"]
        assert len(sent) == 1 and sent[0]["data"]["speed_limit_pct"] == 50.0
        # 같은 값이 다시 와도(1 Hz 재발행) 따로 보내지 않는다
        apply_update(state, "speed_limit", speed_limit_to_dict(msg(50.0)), datetime.now(timezone.utc))
        hub.mark_dirty()
        again = [ws.receive_json() for _ in range(2)]
        assert not [m for m in again if m["type"] == "speed_limit"]
        apply_update(state, "speed_limit", speed_limit_to_dict(msg(1.0)), datetime.now(timezone.utc))
        hub.mark_dirty()
        later = [ws.receive_json() for _ in range(3)]
        stop = [m for m in later if m["type"] == "speed_limit"]
        assert len(stop) == 1 and stop[0]["data"]["stop_reason"] == "obstacle_ahead"
