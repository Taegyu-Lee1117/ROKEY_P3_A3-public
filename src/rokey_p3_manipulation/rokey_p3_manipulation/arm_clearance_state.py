"""`ArmClearance` 발행에 쓰는 순수 규칙. ROS 를 import 하지 않는다. 계약 v1 11.6절.

- epoch: 발행 노드가 본 **마지막 `RESET_DONE` 의 epoch**(리셋 전은 1). `RESET_BEGIN` 으로 올리지 않는다.
  이벤트를 하나도 못 받았으면 epoch 를 모른다 → 발행하지 않는다(orchestrator 의 값을 추측하지 않는다).
- seq: 판정에 쓴 `joint_states` 의 stamp 가 sim time 으로 앞으로 갔을 때만 +1. 발행 주기와 무관하다.
- holding: 물리 경로의 흡착 입력은 `GripperState` 뿐이다(기존 Bool 은 쓰지 않는다). epoch 가 다르거나, 1.0 s(wall)
  안에 받지 못했거나, seq 가 1.0 s 동안 늘지 않았거나, state 가 UNKNOWN 이면 "모름"(None)이다.
"""

import math
from collections import namedtuple

EpochView = namedtuple('EpochView', ('epoch', 'fenced', 'reason'))


def publish_epoch(seen_epoch, done_epoch, fenced):
    """(본 이벤트 중 가장 큰 epoch, 마지막 RESET_DONE epoch, barrier 중인가) → EpochView.

    epoch 가 None 이면 발행하지 않는다. fenced 면 발행은 하되 clearance 는 UNKNOWN 이다.
    """
    if not seen_epoch or seen_epoch < 1:
        return EpochView(None, False, 'epoch 를 모른다(이벤트를 아직 못 받았다)')
    epoch = max(int(done_epoch or 0), 1)
    if fenced:
        return EpochView(epoch, True, '리셋 barrier 중')
    return EpochView(epoch, False, '')


class StampSeq:
    """판정에 쓴 입력 stamp(sim 초)가 앞으로 갔을 때만 seq 를 올린다. epoch 가 바뀌면 0 부터 다시 센다."""

    def __init__(self):
        self.seq = 0
        self._stamp = None
        self._epoch = None

    def next(self, stamp_s, epoch):
        if epoch != self._epoch:
            self._epoch, self._stamp, self.seq = epoch, None, 0
        if stamp_s is not None and math.isfinite(stamp_s) and (self._stamp is None or stamp_s > self._stamp):
            self._stamp = stamp_s
            self.seq += 1
        return self.seq


class GripperView:
    """`GripperState` 마지막 수신과 seq 증가 시각(wall). holding() 은 True/False/None."""

    def __init__(self, stale_after_s, held, released):
        self._stale_after_s = stale_after_s
        self._held, self._released = held, released
        self._state = self._epoch = self._seq = None
        self._received_at = self._advanced_at = None

    def update(self, epoch, seq, state, wall_now):
        if self._epoch != epoch or self._seq is None or seq > self._seq:
            self._advanced_at = wall_now
        self._epoch, self._seq, self._state, self._received_at = epoch, seq, state, wall_now

    def clear(self):
        self._state = self._epoch = self._seq = None
        self._received_at = self._advanced_at = None

    def holding(self, epoch, wall_now):
        """(파지 여부 또는 None, 이유)."""
        if self._received_at is None:
            return None, 'GripperState 를 받은 적이 없다'
        if self._epoch != epoch:
            return None, f'GripperState epoch {self._epoch} ≠ {epoch}'
        if wall_now - self._received_at > self._stale_after_s:
            return None, 'GripperState 가 오래됐다'
        if wall_now - self._advanced_at > self._stale_after_s:
            return None, 'GripperState seq 가 늘지 않는다'
        if self._state == self._held:
            return True, ''
        if self._state == self._released:
            return False, ''
        return None, 'GripperState state 가 UNKNOWN 이다'
