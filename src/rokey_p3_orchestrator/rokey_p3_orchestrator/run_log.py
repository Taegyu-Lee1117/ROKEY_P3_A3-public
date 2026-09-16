"""run 기록. 이벤트·주문 상태·평가 관측을 한 줄 JSON 으로. ROS 를 import 하지 않는다.

event_logger 가 쓰는 순수 로직이다. 여기서 정하는 것은 한 가지다:
**run 기록의 SUCCESS 는 /evaluator/cabinet 관측만이 근거다**(계약 8절, 시나리오 5절).
오케스트레이터가 낸 DELIVERED 는 주장이고, 주장만으로는 SUCCESS 가 되지 않는다.
"""

import json
import re

from rokey_p3_orchestrator.terminal_states import ABORT, HOLD_RETURN, SUCCESS, TIMEOUT

# 오케스트레이터의 주장. 종료 상태가 아니다(ADR 0001 주문 상태 절).
CLAIM_ACCEPTED = 'ACCEPTED'
CLAIM_IN_PROGRESS = 'IN_PROGRESS'
CLAIM_DELIVERED = 'DELIVERED'

REASON_NOT_OBSERVED = 'eval_not_observed'
REASON_CLAIM_DISAGREES = 'claim_disagrees'
REASON_NOT_TERMINAL = 'run_ended_before_terminal'
REASON_CLAIMED_SUCCESS = 'orchestrator_claimed_success'

# OrderStatus.msg 의 state 값 → 이름. 2 는 인터페이스 v1.1 의 STATE_DELIVERED 다.
ORDER_STATE_NAMES = {
    0: CLAIM_ACCEPTED,
    1: CLAIM_IN_PROGRESS,
    2: CLAIM_DELIVERED,
    10: SUCCESS,
    11: HOLD_RETURN,
    12: ABORT,
    13: TIMEOUT,
}

_HOST = re.compile(r'^[a-z0-9][a-z0-9-]{0,31}$')
_NONCE = re.compile(r'^[0-9a-f]{8}$')


def state_name(value):
    """OrderStatus.state 정수를 이름으로. 모르는 값은 그대로 보여 준다."""
    return ORDER_STATE_NAMES.get(value, f'UNKNOWN_{value}')


def run_id(started_utc, host, nonce):
    """naming.md 의 run ID = UTC compact + host + 8자리 hex."""
    if not _HOST.match(host or ''):
        raise ValueError(f'host 가 run ID 규칙에 안 맞는다: {host!r}')
    if not _NONCE.match(nonce or ''):
        raise ValueError(f'nonce 는 8자리 소문자 hex 여야 한다: {nonce!r}')
    return f"{started_utc.strftime('%Y%m%dT%H%M%SZ')}-{host}-{nonce}"


def jsonl(record):
    """한 줄 JSON. 키 순서를 고정해 diff 가 읽힌다."""
    return json.dumps(record, ensure_ascii=False, sort_keys=True) + '\n'


def judge(claim, observed, reason=''):
    """run 기록의 종료 상태를 정한다.

    관측이 있으면 SUCCESS 다. 관측이 없으면 오케스트레이터의 주장으로 닫되
    DELIVERED 주장은 SUCCESS 가 아니라 ABORT(eval_not_observed)다.
    """
    if observed:
        if claim in (HOLD_RETURN, ABORT, TIMEOUT):
            return SUCCESS, REASON_CLAIM_DISAGREES
        return SUCCESS, ''
    if claim == CLAIM_DELIVERED:
        return ABORT, REASON_NOT_OBSERVED
    if claim in (HOLD_RETURN, ABORT, TIMEOUT):
        return claim, reason
    if claim == SUCCESS:
        # 계약 2.5절: 오케스트레이터는 SUCCESS 를 내지 않는다. 냈으면 기록에 남긴다.
        return ABORT, REASON_CLAIMED_SUCCESS
    return ABORT, REASON_NOT_TERMINAL


class OrderLedger:
    """한 run 동안 주문마다 무엇을 주장했고 무엇이 관측됐는지 모은다."""

    def __init__(self):
        self._orders = {}

    def _row(self, order_id):
        return self._orders.setdefault(order_id, {
            'order_id': order_id,
            'request_id': '',
            'claim': '',
            'claim_reason': '',
            'observed': False,
            'cabinet_id': '',
        })

    def note_status(self, order_id, state, reason='', request_id=''):
        """OrderStatus 한 건. 나중 것이 앞의 주장을 덮는다."""
        row = self._row(order_id)
        row['claim'] = state
        row['claim_reason'] = reason
        if request_id:
            row['request_id'] = request_id

    def note_observation(self, order_id, cabinet_id, present):
        """CabinetObservation 한 건. present=true 한 번이면 관측된 것이다."""
        row = self._row(order_id)
        if present:
            row['observed'] = True
            row['cabinet_id'] = cabinet_id

    def records(self):
        """주문마다 run 기록 한 줄. 처음 본 순서를 지킨다."""
        out = []
        for row in self._orders.values():
            state, reason = judge(row['claim'], row['observed'], row['claim_reason'])
            out.append({
                'order_id': row['order_id'],
                'request_id': row['request_id'],
                'claim': row['claim'],
                'observed': row['observed'],
                'cabinet_id': row['cabinet_id'],
                'state': state,
                'reason': reason,
            })
        return out
