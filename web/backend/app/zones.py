"""구역 목록 — `zones.yaml` 을 읽어 배송 목적지 후보를 낸다. 순수(ROS import 없음).

원문(`src/rokey_p3_description/config/zones.yaml`, **다른 사람 레인 — 읽기만 한다**):

    frame: map
    zones:
      load:      {kind: load, ...}
      dock_1:    {kind: dock, ...}
      bed_a1:    {kind: bed, ...}
      station_a: {kind: station, ...}

구역 ID 규칙: `pharm`, `load`, `dock_N`, `ward_x`, `station_x`, `room_xN`, `bed_xN`.
**배송 목적지가 될 수 있는 것은 `kind` 가 bed·room·station 인 것뿐이다** — load·dock 은 아니다.

지금 main 에 있는 구역은 load·dock_1·bed_a1·station_a 넷뿐이고 좌표는 전부 0(미측정)이다.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

# 배송 목적지가 될 수 있는 kind
DESTINATION_KINDS = frozenset({"bed", "room", "station"})

# **orchestrator 는 zones.yaml 을 읽지 않는다.** destination_id 는 구역 ID 정규식만 통과하면
# 수락된다. 그래서 검증은 이 식으로 하고, zones.yaml 은 후보 목록 표시에만 쓴다.
#
# `rokey_p3_navigation/zones.py` 의 `_ZONE` 원문과 같다. dock 은 **1 부터**이고 앞자리 0 이 없다
# (`dock_0`·`dock_01` 은 구역 ID 가 아니다).
ZONE_ID_RE = re.compile(
    r"^(pharm|load|dock_[1-9][0-9]*|ward_[a-z]|station_[a-z]|room_[a-z][0-9]+|bed_[a-z][0-9]+)$")

# zones.yaml 을 못 찾았을 때만 쓰는 후보 목록. 검증용이 아니다 —
# 여기 없어도 정규식을 통과하면 수락된다.
MOCK_ZONES: dict[str, str] = {"bed_a1": "bed", "station_a": "station"}

#: 기본은 저장소 원문. simulation 소유 파일이라 **읽기만 한다.**
_ZONES_RELATIVE = Path("src/rokey_p3_description/config/zones.yaml")


def default_zones_path() -> Path | None:
    for base in Path(__file__).resolve().parents:
        candidate = base / _ZONES_RELATIVE
        if candidate.is_file():
            return candidate
    return None


def is_zone_id(destination_id: str | None) -> bool:
    """orchestrator 가 수락할 모양인가. **zones.yaml 에 있는지는 보지 않는다.**

    zones.yaml 에 없는 구역은 수락된 뒤 실물 fleet 의 GoToZone 거부로 드러난다
    (HOLD_RETURN, reason `goto_rejected`). pharmacy_only 에서는 드러나지 않는다.
    """
    return bool(destination_id) and ZONE_ID_RE.match(destination_id) is not None


def parse_zones(doc: Any) -> dict[str, str]:
    """`{frame: ..., zones: {id: {kind: ...}}}` → `{구역 ID: kind}`. 모르면 빈 맵."""
    if not isinstance(doc, dict):
        return {}
    zones = doc.get("zones")
    if not isinstance(zones, dict):
        return {}
    out: dict[str, str] = {}
    for zone_id, value in zones.items():
        if not isinstance(zone_id, str) or not zone_id.strip():
            continue
        kind = value.get("kind") if isinstance(value, dict) else None
        out[zone_id.strip()] = str(kind).strip().lower() if kind else ""
    return out


def load_zones(path: str | Path | None) -> dict[str, str]:
    if not path:
        return {}
    p = Path(path)
    if not p.is_file():
        return {}
    try:
        import yaml
        return parse_zones(yaml.safe_load(p.read_text(encoding="utf-8")))
    except Exception:  # noqa: BLE001 - 남의 레인 파일이 깨졌다고 우리가 죽지 않는다
        return {}


def destinations(zones: dict[str, str]) -> list[dict[str, str]]:
    """배송 목적지로 고를 수 있는 구역만 골라 낸다."""
    return [{"destination_id": zone_id, "kind": kind}
            for zone_id, kind in sorted(zones.items())
            if kind in DESTINATION_KINDS]
