"""실물 ROS 2 브리지 — 구독해서 `WorldState` 에 넣는다. **이 파일만 rclpy 를 import 한다.**

나머지(`state`·`alarms`·`ros_convert`·`order_pool`·`zones`)는 ROS 없이 돈다. 그래서 상태
조립과 알람 판정 전체가 `--mock` 으로 검증된다. 여기서 하는 일은 **배선뿐**이다.

스레드: rclpy 는 제 스레드에서 돌고, `WorldState` 는 asyncio 루프에서만 만진다.
콜백은 변환만 하고 `loop.call_soon_threadsafe` 로 넘긴다 — 상태를 두 스레드가 만지지 않는다.

QoS 는 `status_monitor_node.py` 의 것을 그대로 쓴다(`ros_qos.py` 를 import). 같은 토픽을
다른 QoS 로 구독하면 한쪽만 메시지를 못 받는 일이 생긴다.
"""

from __future__ import annotations

import asyncio
import contextlib
import threading
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Any

import rclpy
from rclpy.clock import Clock, ClockType
from rclpy.executors import ExternalShutdownException, SingleThreadedExecutor
from rclpy.node import Node
from rcl_interfaces.msg import Log
from rosgraph_msgs.msg import Clock as ClockMsg
from std_msgs.msg import Bool

from rokey_p3_interfaces.action import Deliver
from rokey_p3_interfaces.msg import (
    BeltState,
    CabinetObservation,
    DeliveryRequest,
    DispenserStatus,
    Event,
    Order,
    OrderStatus,
)
from rokey_p3_interfaces.srv import Reset
from rokey_p3_orchestrator.ros_qos import heartbeat_qos, latched_qos, sensor_qos

from app.ros_convert import (
    LOG_WARN,
    belt_state_to_dict,
    bool_value,
    cabinet_observation_to_dict,
    clock_to_seconds,
    dispenser_status_to_dict,
    event_to_dict,
    log_to_dict,
    order_status_to_dict,
)
from app.state import WorldState

M0609_ID = "m0609"
ROSOUT_DEPTH = 200
SERVICE_WAIT_S = 5.0


class BridgeNode(Node):
    """구독 전용 노드 + (명령이 열렸을 때만) 리셋 서비스·배송 액션 클라이언트.

    운영 노드가 아니다. `--allow-commands` 없이 띄우면 **발행도 서비스 호출도 하지 않는다.**
    """

    def __init__(self, submit: Callable[[str, Any], None], *,
                 robot_id: str = "amr_1", show_evaluator: bool = False,
                 allow_commands: bool = False, context=None) -> None:
        # **context 를 반드시 넘긴다.** 안 넘기면 전역 기본 컨텍스트를 쓰는데, 우리는
        # 전용 컨텍스트를 init 했으므로 "rclpy.init() has not been called" 로 죽는다.
        super().__init__("web_gateway", context=context)
        self._submit = submit
        robot = f"/{robot_id}"

        self.create_subscription(ClockMsg, "/clock", self._on_clock, sensor_qos(1))
        self.create_subscription(Event, "/events", self._on_event, latched_qos(500))
        self.create_subscription(OrderStatus, "/orders/status", self._on_order, latched_qos(50))
        self.create_subscription(DispenserStatus, "/pharmacy/dispenser/status",
                                 self._on_dispenser, latched_qos(1))
        for key, topic in (("arm_at_home", f"{robot}/arm/at_home"),
                           ("base_stopped", f"{robot}/base/stopped"),
                           ("gripper_holding", f"{robot}/gripper/holding"),
                           ("m0609_at_home", f"/{M0609_ID}/arm/at_home")):
            self.create_subscription(Bool, topic, self._signal_callback(key), heartbeat_qos())
        self.create_subscription(BeltState, "/pharmacy/belt", self._on_belt, heartbeat_qos())
        # /rosout 은 reliable + transient_local 로 발행된다. 같은 내구성으로 받아야 한다.
        self.create_subscription(Log, "/rosout", self._on_log, latched_qos(ROSOUT_DEPTH))
        if show_evaluator:
            # 평가 전용 경로다. 표시만 하고 판정에 쓰지 않는다 (계약 2.1절).
            self.create_subscription(CabinetObservation, "/evaluator/cabinet",
                                     self._on_cabinet, latched_qos(50))

        # 명령을 안 열었으면 클라이언트를 **만들지도 않는다.**
        self.reset_client = self.create_client(Reset, "/orchestrator/reset") \
            if allow_commands else None
        self.deliver_client = None
        if allow_commands:
            from rclpy.action import ActionClient
            self.deliver_client = ActionClient(self, Deliver, "/deliver")

    # ── 구독 ────────────────────────────────────────────────────────────

    def _on_clock(self, msg):
        self._submit("clock", clock_to_seconds(msg))

    def _on_event(self, msg):
        self._submit("event", event_to_dict(msg))

    def _on_order(self, msg):
        self._submit("order", order_status_to_dict(msg))

    def _on_dispenser(self, msg):
        self._submit("dispenser", dispenser_status_to_dict(msg))

    def _on_belt(self, msg):
        self._submit("belt", belt_state_to_dict(msg))

    def _on_cabinet(self, msg):
        self._submit("cabinet", cabinet_observation_to_dict(msg))

    def _on_log(self, msg):
        record = log_to_dict(msg)
        if record["level_value"] >= LOG_WARN:   # WARN 미만은 담지 않는다 (API.md §5)
            self._submit("log", record)

    def _signal_callback(self, key: str):
        def callback(msg):
            self._submit("signal", {"key": key, "value": bool_value(msg)})
        return callback


class RosBridge:
    """rclpy 를 제 스레드에서 돌리고, 받은 것을 asyncio 루프로 넘긴다."""

    def __init__(self, state: WorldState, *, robot_id: str = "amr_1",
                 show_evaluator: bool = False, allow_commands: bool = False,
                 on_change: Callable[[], None] | None = None) -> None:
        self.state = state
        self.robot_id = robot_id
        self.show_evaluator = show_evaluator
        self.allow_commands = allow_commands
        self.on_change = on_change or (lambda: None)
        self.node: BridgeNode | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._executor: SingleThreadedExecutor | None = None
        self._thread: threading.Thread | None = None
        self._context = None

    # ── 수명 ────────────────────────────────────────────────────────────

    def start(self) -> None:
        self._loop = asyncio.get_running_loop()
        self._context = rclpy.Context()
        self._context.init()
        self.node = BridgeNode(self._submit, robot_id=self.robot_id,
                               show_evaluator=self.show_evaluator,
                               allow_commands=self.allow_commands,
                               context=self._context)
        self._executor = SingleThreadedExecutor(context=self._context)
        self._executor.add_node(self.node)
        self._thread = threading.Thread(target=self._spin, name="ros-bridge", daemon=True)
        self._thread.start()

    def _spin(self) -> None:
        with contextlib.suppress(ExternalShutdownException, KeyboardInterrupt):
            self._executor.spin()

    def stop(self) -> None:
        if self._executor is not None:
            self._executor.shutdown()
        if self.node is not None:
            self.node.destroy_node()
        if self._thread is not None:
            self._thread.join(timeout=5.0)
        if self._context is not None and self._context.ok():
            self._context.try_shutdown()

    # ── 스레드 경계 ─────────────────────────────────────────────────────

    def _submit(self, kind: str, payload: Any) -> None:
        """ROS 스레드에서 불린다. 상태는 만지지 않고 루프로 넘기기만 한다."""
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        loop.call_soon_threadsafe(self._apply, kind, payload, datetime.now(timezone.utc))

    def _apply(self, kind: str, payload: Any, wall: datetime) -> None:
        """asyncio 루프에서만 불린다 — WorldState 를 만지는 유일한 자리."""
        state = self.state
        if kind == "clock":
            state.note_clock(payload, wall)
        elif kind == "event":
            state.note_event(payload, wall)
        elif kind == "order":
            state.note_order(payload)
        elif kind == "dispenser":
            state.note_dispenser(payload, wall)
        elif kind == "belt":
            state.note_belt(payload, wall)
        elif kind == "signal":
            state.note_signal(payload["key"], payload["value"], wall)
        elif kind == "cabinet":
            state.note_cabinet(payload["order_id"], payload["cabinet_id"],
                               payload["present"], wall)
        elif kind == "log":
            state.note_log(payload, wall)
        self.on_change()

    # ── 명령 (열렸을 때만) ──────────────────────────────────────────────

    def call_reset(self) -> tuple[bool, str]:
        """`/orchestrator/reset` 을 부른다. 요청의 epoch 은 무시되므로 0 을 보낸다.

        **응답의 `message` 를 파싱하지 않는다** — 새 epoch 은 뒤따르는 RESET_BEGIN 이 말한다.
        """
        client = self.node.reset_client if self.node else None
        if client is None:
            return False, "명령이 열려 있지 않다"
        if not client.wait_for_service(timeout_sec=SERVICE_WAIT_S):
            return False, "/orchestrator/reset 서비스가 없다"
        future = client.call_async(Reset.Request(epoch=0))
        # 실행기는 다른 스레드에 있다. 여기서는 결과만 기다린다.
        done = threading.Event()
        future.add_done_callback(lambda _f: done.set())
        if not done.wait(timeout=SERVICE_WAIT_S):
            return False, "/orchestrator/reset 응답이 없다"
        response = future.result()
        return bool(response.ok), response.message

    def send_delivery(self, body: dict[str, Any]) -> tuple[bool, str]:
        """`/deliver` 액션에 goal 을 보낸다. 수락 여부만 돌려준다.

        진행은 `/events` 로 본다 — 액션 피드백을 따로 쓰지 않는다. **거부에는 사유가 없다.**
        """
        client = self.node.deliver_client if self.node else None
        if client is None:
            return False, "명령이 열려 있지 않다"
        if not client.wait_for_server(timeout_sec=SERVICE_WAIT_S):
            return False, "/deliver 액션 서버가 없다"
        request = DeliveryRequest(
            request_id=body.get("request_id", ""),
            mode=int(body.get("mode") or 0),
            destination_id=body.get("destination_id", ""),
            orders=[Order(order_id=o.get("order_id", ""),
                          patient_id=str(o.get("patient_id") or ""),
                          item_id=str(o.get("item_id") or ""))
                    for o in body.get("orders") or []],
        )
        request.header.stamp = Clock(clock_type=ClockType.ROS_TIME).now().to_msg()
        goal_future = client.send_goal_async(Deliver.Goal(request=request))
        done = threading.Event()
        goal_future.add_done_callback(lambda _f: done.set())
        if not done.wait(timeout=SERVICE_WAIT_S):
            return False, "/deliver 가 응답하지 않는다"
        handle = goal_future.result()
        if not handle.accepted:
            # goal 거부에는 사유가 실려 오지 않는다 (API.md §0.4).
            return False, "orchestrator 가 요청을 거부했다 (사유 없음)"
        return True, ""
