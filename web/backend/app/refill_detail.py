"""`REFILL_DONE.detail` 파서 — 순수 함수. ROS import 없음.

`detail` 은 계약 2.6절에서 **사람이 읽는 메모**이고 판정에 쓰지 않는다. 구조 파싱은
`REQUEST_ACCEPTED`(`request_detail.py`)와 이 파일 **둘만 예외**다.

조제실 장면 v2 에서 팔 노드는 compact JSON 한 줄을 낸다:

    {"item":"drug-amox","slot":"a","kind":"cylinder","cell":"floor_left/r0c1",
     "target":"round","seed":0,"draw":3,"clearance":0.011}

v1 은 `refill_sequence` 의 문자열이다: `"<item_id> slot <a|b>"` + lot 이 있으면 `" lot <lot_id>"`.
**v1 문자열은 일부러 파싱하지 않는다** — 두 형식을 다 읽으면 유지할 규칙이 둘이 되고,
v1 형식은 소비자를 위한 계약이 아니라 팔 노드 내부 문구다. 원문은 `event.detail` 에 그대로 있다.
"""

from __future__ import annotations

import json
from typing import Any

#: 약통 종류. 계약에 없는 값은 내려보내지 않는다.
KINDS = ("cylinder", "module")
#: 수납 종류.
TARGETS = ("round", "module")

#: `refill` 객체의 필드. 파싱이 안 되면 전부 None 이다.
FIELDS = ("item", "slot", "kind", "cell", "target", "seed", "draw", "clearance")


def _text(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    return value or None


def _upper(value: str | None) -> str | None:
    return value.upper() if value else None


def _one_of(value: Any, allowed: tuple[str, ...]) -> str | None:
    """알려진 값만 통과시킨다. 모르는 것은 None — 화면이 그릴 수 없는 것을 내려보내지 않는다."""
    text = _text(value)
    return text if text in allowed else None


def _int(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _number(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value)


def parse_refill_detail(detail: str | None) -> dict[str, Any] | None:
    """v2 JSON 이면 파생 필드, 아니면 None.

    `detail` 은 신뢰할 수 없는 자유 문자열이다 — 어떤 입력에도 예외를 던지지 않는다.
    """
    if not isinstance(detail, str) or not detail.strip():
        return None
    try:
        raw = json.loads(detail)
    except (ValueError, TypeError):
        return None                      # v1 문자열이거나 깨진 JSON
    if not isinstance(raw, dict):
        return None

    parsed = {
        "item": _text(raw.get("item")),
        # 팔은 소문자로 내지만 **대문자로 맞춘다.** `dispenser.slots[].slot_name` 이
        # "A"/"B" 이므로, 소문자로 두면 화면이 "방금 보충된 칸" 을 찾을 때 "a" == "A" 가
        # 거짓이 되어 **조용히 아무것도 강조되지 않는다**(예외도 안 나고 화면도 안 깨진다).
        # 무엇이 실제로 왔는지는 `event.detail` 원문이 그대로 들고 있다.
        "slot": _upper(_text(raw.get("slot"))),
        "kind": _one_of(raw.get("kind"), KINDS),
        "cell": _text(raw.get("cell")),
        "target": _one_of(raw.get("target"), TARGETS),
        "seed": _int(raw.get("seed")),
        "draw": _int(raw.get("draw")),
        "clearance": _number(raw.get("clearance")),
    }
    if all(v is None for v in parsed.values()):
        return None                      # JSON 이긴 해도 우리 것이 아니다
    return parsed


def refill_summary(detail: str | None, stamp: float) -> dict[str, Any]:
    """`dispenser.last_refill` 한 장.

    `parsed` 는 **구조 파싱이 됐는가**일 뿐이고 **장면 버전이 아니다** — 서버는 장면 버전을
    모른다. `"v1"`/`"v2"` 같은 값을 쓰면 다음 사람이 이걸로 장면 버전을 판단한다.
    파싱이 안 됐으면 구조 필드는 전부 None 이고 원문은 `event.detail` 에 있다.
    """
    fields = parse_refill_detail(detail)
    if fields is None:
        return {"stamp": stamp, "parsed": False, **dict.fromkeys(FIELDS)}
    return {"stamp": stamp, "parsed": True, **fields}
