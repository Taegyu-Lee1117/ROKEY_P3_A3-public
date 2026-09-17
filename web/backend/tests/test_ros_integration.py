"""실제 rclpy 로 한 바퀴. **기본 실행에서 빠진다** (`pytest.ini` 의 `-m "not ros"`).

    python -m pytest tests/ -q -m ros

rclpy 와 빌드된 워크스페이스가 있어야 돈다. skip 이 아니라 마커로 분리한 이유:
skip 이면 없는 환경에서 조용히 넘어가 "안 돌았는데 초록" 이 된다. 마커면 안 부른 것이
분명하고, 부르면 없을 때 **실패**한다.

가짜 발행 노드 → 게이트웨이 브리지 → snapshot. 배선이 실제 DDS 를 타고 도는지 본다.
"""

from __future__ import annotations

import asyncio
import os

import pytest

# 돌고 있는 스택(118)과 섞이지 않게 다른 도메인을 쓴다. 컨텍스트를 만들기 전에 정해야 한다.
os.environ.setdefault("ROS_DOMAIN_ID", "119")

pytestmark = pytest.mark.ros

rclpy = pytest.importorskip("rclpy", reason="-m ros 로 부르려면 워크스페이스를 source 해야 한다")


def _imports():
    from rclpy.node import Node
    from rosgraph_msgs.msg import Clock as ClockMsg
    from std_msgs.msg import Bool

    from rokey_p3_interfaces.msg import Event
    from rokey_p3_orchestrator.ros_qos import heartbeat_qos, latched_qos, sensor_qos
    return Node, ClockMsg, Bool, Event, heartbeat_qos, latched_qos, sensor_qos


async def _run_once():
    from app.ros_bridge import RosBridge
    from app.state import WorldState

    Node, ClockMsg, Bool, Event, heartbeat_qos, latched_qos, sensor_qos = _imports()

    state = WorldState()
    bridge = RosBridge(state, robot_id="amr_1")
    bridge.start()
    try:
        context = rclpy.Context()
        context.init()
        talker = Node("fake_talker", context=context)
        events = talker.create_publisher(Event, "/events", latched_qos(500))
        arm = talker.create_publisher(Bool, "/amr_1/arm/at_home", heartbeat_qos())
        clock = talker.create_publisher(ClockMsg, "/clock", sensor_qos(1))

        event = Event()
        event.header.stamp.sec = 2
        event.name = "REQUEST_ACCEPTED"
        event.request_id = "req-int-1"
        event.epoch = 1
        event.detail = '{"mode":1,"destination_id":"bed_a1","orders":[]}'

        clock_msg = ClockMsg()
        clock_msg.clock.sec = 42

        # 구독자가 붙을 틈을 주고 여러 번 보낸다 (heartbeat 는 latched 가 아니다)
        for _ in range(30):
            events.publish(event)
            arm.publish(Bool(data=True))
            clock.publish(clock_msg)
            await asyncio.sleep(0.1)
            if state.seq > 0 and "arm_at_home" in state.signals:
                break

        talker.destroy_node()
        context.try_shutdown()
        await asyncio.sleep(0.3)
        return state
    finally:
        bridge.stop()


def test_a_real_publisher_reaches_the_snapshot():
    from datetime import datetime, timezone

    state = asyncio.run(_run_once())
    snap = state.snapshot(datetime.now(timezone.utc))

    assert snap["epoch"] == 1, "이벤트가 DDS 를 타고 오지 않았다"
    assert snap["trip"] is not None
    assert snap["trip"]["request_id"] == "req-int-1"
    # #104 형식 detail 이 실물 경로에서도 파싱된다
    assert snap["trip"]["mode"] == 1
    assert snap["trip"]["mode_source"] == "event_detail"
    assert snap["trip"]["destination_id"] == "bed_a1"
    # 하트비트 신호도 왔다
    assert snap["signals"]["arm_at_home"]["value"] is True
    assert snap["clock"]["sim_s"] == 42.0
