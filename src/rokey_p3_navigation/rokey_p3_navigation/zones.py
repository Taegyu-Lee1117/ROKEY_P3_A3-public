"""구역 ID 후보 (시나리오 7절). ROS 를 import 하지 않는다."""

import re

_ZONE = re.compile(r'^(pharm|load|dock_[1-9][0-9]*|ward_[a-z]|station_[a-z]|room_[a-z][0-9]+|bed_[a-z][0-9]+)$')


def is_zone_id(zone_id):
    """계약 후보 규칙에 맞는 구역 ID 인가."""
    return bool(_ZONE.match(zone_id or ''))
