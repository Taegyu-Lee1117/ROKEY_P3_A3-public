"""고장 흉내 — **개발 전용. 시연 절차에 없다.**

알람은 대부분 실물이 고장 났을 때만 뜬다. 그래서 화면이 그 알람을 제대로 그리는지
시연 전에 확인할 방법이 없다. 이 모듈은 **mock 재생 데이터만** 비틀어서 고장을 만든다.

**알람 규칙과 `WorldState` 코드 경로는 손대지 않는다.** 실물이 타는 그 길을 그대로 타야
확인에 의미가 있다 — 화면에 알람을 억지로 꽂아 넣는 것이 아니다.

    --mock-fault clock_stop
    --mock-fault stale:m0609_at_home,refill_fail

`--mock` 없이 주면 기동을 거부한다.
"""

from __future__ import annotations

from typing import Any

# clock_stop 이 시계를 얼려 버리는 sim 시각. 앞부분은 정상으로 보이다가 멈춘다.
CLOCK_FREEZE_AT_SIM_S = 10.0

STALE_PREFIX = "stale:"
SIMPLE_FAULTS = ("stuck_reset", "clock_stop", "refill_fail", "order_timeout")

# stale:<key> 에 쓸 수 있는 신호 키 (status_view 와 같다)
STALE_KEYS = ("arm_at_home", "base_stopped", "gripper_holding", "belt", "m0609_at_home")

HELP = (
    "이름: " + " | ".join(SIMPLE_FAULTS) + " | stale:<신호키>"
    + "   (신호키: " + ", ".join(STALE_KEYS) + ")"
)


class FaultSpecError(ValueError):
    """모르는 고장 이름. 오타를 조용히 무시하면 '왜 안 뜨지' 로 시간을 버린다."""


class Faults:
    """어떤 고장을 켰나. 아무것도 안 켜면 모든 검사가 False 다."""

    def __init__(self, names: list[str] | None = None) -> None:
        self.names = list(names or [])
        self.stuck_reset = "stuck_reset" in self.names
        self.clock_stop = "clock_stop" in self.names
        self.refill_fail = "refill_fail" in self.names
        self.order_timeout = "order_timeout" in self.names
        self.stale_keys = {n[len(STALE_PREFIX):] for n in self.names
                           if n.startswith(STALE_PREFIX)}

    def __bool__(self) -> bool:
        return bool(self.names)

    @property
    def active(self) -> list[str]:
        """snapshot 과 기동 로그에 싣는 목록. 화면이 '고장 흉내 중' 배지를 띄운다."""
        return list(self.names)


def parse_faults(spec: str | None) -> Faults:
    """`"clock_stop,stale:belt"` → Faults. 모르는 이름이면 FaultSpecError."""
    if not spec:
        return Faults()
    names: list[str] = []
    for raw in spec.split(","):
        name = raw.strip()
        if not name:
            continue
        if name in SIMPLE_FAULTS:
            names.append(name)
        elif name.startswith(STALE_PREFIX):
            key = name[len(STALE_PREFIX):]
            if key not in STALE_KEYS:
                raise FaultSpecError(
                    f"모르는 신호 키: {key!r} (쓸 수 있는 것: {', '.join(STALE_KEYS)})")
            names.append(name)
        else:
            raise FaultSpecError(f"모르는 고장 이름: {name!r}\n{HELP}")
    return Faults(names)


def apply_to_frame(frame: dict[str, Any], faults: Faults) -> dict[str, Any] | None:
    """fixture 프레임 한 장을 고장에 맞게 비튼다. None 이면 그 프레임을 버린다.

    **여기서만 데이터를 바꾼다.** 상태 조립과 알람 판정은 손대지 않는다.
    """
    if not faults:
        return frame
    kind, data = frame["kind"], frame["data"]

    if kind == "event":
        name = data.get("name")
        # 보충이 끝나지 않는다 → REFILL_FAILED
        if faults.refill_fail and name in ("REFILL_DONE", "DISPENSER_RESUMED"):
            return None

    elif kind == "signal":
        # 그 신호가 t=0 이후로 갱신되지 않는다 → STATUS_STALE
        if data.get("key") in faults.stale_keys and frame["t"] > 0.0:
            return None

    elif kind == "dispenser":
        # 보충이 안 끝났으니 조제기도 계속 멈춰 있어야 앞뒤가 맞는다
        if faults.refill_fail and frame["t"] > 26.0 and not data.get("paused_item_ids"):
            return None

    elif kind == "order":
        # 주문이 시간초과로 닫힌다 → TIMEOUT
        if faults.order_timeout and int(data.get("state", 0)) == 11:
            return {**frame, "data": {**data, "state": 13, "reason": "delivery_timeout"}}

    return frame


def clock_frozen_at(faults: Faults, sim_s: float) -> bool:
    """clock_stop 이 켜졌고 얼릴 시각을 지났는가."""
    return faults.clock_stop and sim_s >= CLOCK_FREEZE_AT_SIM_S
