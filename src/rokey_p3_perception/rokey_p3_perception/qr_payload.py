"""QR 내용 해석. 계약 2.4·7절. ROS 를 import 하지 않는다.

- 접두로 종류를 정한다: `pt-` 환자, `st-` 스테이션, `ord-` 봉투.
- 봉투는 **QR 내용 전체가 주문 ID** 다(`Order.msg`: order_id = 봉투 QR 내용).
  환자·스테이션은 접두를 뗀 뒤가 ID 다(`pt-<환자 ID>`, `st-<스테이션 zone id>`).
"""

import re

_ID = re.compile(r'^[a-z0-9][a-z0-9_-]{0,63}$')
_ORDER_ID = re.compile(r'^ord-[0-9]{4}$')

KIND_PATIENT = 'patient'
KIND_STATION = 'station'
KIND_POUCH = 'pouch'

# (접두, 종류, ID 에 접두를 남기는가)
PREFIXES = (
    ('ord-', KIND_POUCH, True),
    ('pt-', KIND_PATIENT, False),
    ('st-', KIND_STATION, False),
)


def parse_tag_id(payload):
    """QR 문자열에서 ID 를 뽑는다. 형식이 틀리면 None."""
    text = (payload or '').strip()
    return text if _ID.match(text) else None


def parse_tag(payload):
    """QR 내용 → (종류, ID). 접두가 없거나 형식이 틀리면 (None, None).

    >>> parse_tag('ord-0001')
    ('pouch', 'ord-0001')
    >>> parse_tag('pt-p001')
    ('patient', 'p001')
    >>> parse_tag('st-station_a')
    ('station', 'station_a')
    """
    text = parse_tag_id(payload)
    if text is None:
        return None, None
    for prefix, kind, keep_prefix in PREFIXES:
        if text.startswith(prefix) and len(text) > len(prefix):
            return kind, (text if keep_prefix else text[len(prefix):])
    return None, None


def tag_kind(payload):
    """QR 내용의 종류만. 모르면 None."""
    return parse_tag(payload)[0]


def is_order_id(payload):
    """주문 ID 형식인가. 계약 7절의 `ord-0001`."""
    return bool(_ORDER_ID.match((payload or '').strip()))
