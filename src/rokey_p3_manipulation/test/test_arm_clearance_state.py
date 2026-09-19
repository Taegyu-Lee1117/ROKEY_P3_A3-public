"""L1: ArmClearance 발행 규칙(순수). epoch·seq·GripperState 신선도. 계약 v1 11.6절."""

from rokey_p3_manipulation.arm_clearance_state import GripperView, StampSeq, publish_epoch

HELD, RELEASED, UNKNOWN = 2, 1, 0


def test_epoch_is_unknown_before_any_event():
    assert publish_epoch(0, 0, False).epoch is None
    assert publish_epoch(None, 0, False).epoch is None


def test_epoch_is_one_before_any_reset_and_the_last_reset_done_after():
    assert publish_epoch(1, 0, False) == (1, False, '')
    assert publish_epoch(3, 3, False) == (3, False, '')


def test_reset_begin_does_not_raise_the_epoch():
    # RESET_BEGIN(4) 을 받아 본 epoch 는 4 지만 RESET_DONE 은 3 까지다. barrier 중이다.
    view = publish_epoch(4, 3, True)
    assert view.epoch == 3 and view.fenced and view.reason


def test_seq_moves_only_when_the_stamp_moves_forward():
    seq = StampSeq()
    assert seq.next(10.0, 1) == 1
    assert seq.next(10.0, 1) == 1                    # 같은 표본 반복
    assert seq.next(9.5, 1) == 1                     # 역행
    assert seq.next(None, 1) == 1                    # stamp 없음
    assert seq.next(float('nan'), 1) == 1
    assert seq.next(10.1, 1) == 2
    assert seq.next(0.5, 2) == 1                     # 새 epoch 는 다시 센다(리셋 뒤 sim time 이 작아도)


def gripper():
    return GripperView(1.0, HELD, RELEASED)


def test_gripper_holding_follows_a_fresh_state_of_the_same_epoch():
    view = gripper()
    view.update(epoch=2, seq=10, state=HELD, wall_now=100.0)
    assert view.holding(2, 100.5) == (True, '')
    view.update(epoch=2, seq=11, state=RELEASED, wall_now=100.6)
    assert view.holding(2, 100.7) == (False, '')


def test_gripper_unknown_cases():
    assert gripper().holding(1, 0.0)[0] is None                         # 받은 적 없음
    view = gripper()
    view.update(epoch=1, seq=5, state=HELD, wall_now=10.0)
    assert view.holding(2, 10.1)[0] is None                            # 다른 epoch
    assert view.holding(1, 11.5)[0] is None                            # 1.0 s 넘게 무수신
    view.update(epoch=1, seq=6, state=UNKNOWN, wall_now=12.0)
    assert view.holding(1, 12.1)[0] is None                            # state UNKNOWN


def test_gripper_repeating_the_same_seq_goes_stale():
    view = gripper()
    view.update(epoch=1, seq=5, state=HELD, wall_now=10.0)
    for step in range(1, 12):
        view.update(epoch=1, seq=5, state=HELD, wall_now=10.0 + 0.1 * step)   # 계속 오지만 seq 가 안 는다
    holding, reason = view.holding(1, 11.1)
    assert holding is None and 'seq' in reason


def test_gripper_clear_forgets_everything():
    view = gripper()
    view.update(epoch=1, seq=5, state=HELD, wall_now=10.0)
    view.clear()
    assert view.holding(1, 10.1)[0] is None
