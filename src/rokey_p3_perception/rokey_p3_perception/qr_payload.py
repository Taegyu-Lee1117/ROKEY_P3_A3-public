"""QR 내용 해석. 지금 가정: 내용 = ID 문자열 그대로. ROS 를 import 하지 않는다."""

import re

_ID = re.compile(r'^[a-z0-9][a-z0-9_-]{0,63}$')


def parse_tag_id(payload):
    """QR 문자열에서 ID 를 뽑는다. 형식이 틀리면 None."""
    text = (payload or '').strip()
    return text if _ID.match(text) else None
