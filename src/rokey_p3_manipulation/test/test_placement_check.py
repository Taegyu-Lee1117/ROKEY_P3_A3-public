"""L1: 칸 안착 확인의 순수 판정(계약 11.4 제안). 상자 치수는 시험용 값이다(실제 값 미측정)."""

import math

import pytest

from rokey_p3_manipulation.placement_check import (
    Candidate,
    box_problem,
    dependency_problem,
    inside_box,
    placement_confirmed,
)

BOX = (0.14, 0.11, 0.04)
ORDER = 'ord-0001'


@pytest.mark.parametrize('box', [None, (0.14, 0.11), (0.14, 0.11, 0.0), (0.14, -0.1, 0.04),
                                 (0.14, math.nan, 0.04), ('a', 0.1, 0.1)])
def test_unset_or_invalid_box_cannot_confirm(box):
    assert box_problem(box)
    assert placement_confirmed([Candidate(ORDER, 5.0, (0.0, 0.0, 0.005))], ORDER, 1.0, box)[0] is False


def test_inside_is_strict_on_the_sides_and_closed_in_height():
    assert inside_box((0.0, 0.0, 0.0), BOX)
    assert inside_box((0.069, 0.054, 0.04), BOX)
    assert not inside_box((0.07, 0.0, 0.01), BOX)             # 벽 위(가장자리)는 안착이 아니다
    assert not inside_box((0.0, -0.055, 0.01), BOX)
    assert not inside_box((0.0, 0.0, -0.001), BOX)            # 바닥 아래
    assert not inside_box((0.0, 0.0, 0.041), BOX)             # 칸 위로 떠 있다
    assert not inside_box((math.nan, 0.0, 0.01), BOX)
    assert not inside_box(None, BOX)


def test_confirmed_needs_new_stamp_same_order_and_inside():
    good = Candidate(ORDER, 5.0, (0.01, -0.01, 0.005))
    assert placement_confirmed([good], ORDER, 4.0, BOX) == (True, '')
    for bad in (good._replace(stamp_s=3.9),                    # 해제 명령 전 이미지
                good._replace(stamp_s=None),
                good._replace(order_id='ord-0002'),            # 다른 봉투
                good._replace(point=None),                     # 거리를 모른 검출
                good._replace(point=(0.2, 0.0, 0.005))):       # 칸 밖
        confirmed, reason = placement_confirmed([bad], ORDER, 4.0, BOX)
        assert confirmed is False and reason


def test_any_one_good_candidate_is_enough():
    candidates = [Candidate('ord-0002', 5.0, (0.0, 0.0, 0.005)), Candidate(ORDER, 5.0, (0.0, 0.0, 0.005))]
    assert placement_confirmed(candidates, ORDER, 4.0, BOX)[0] is True


def test_reason_counts_what_was_seen():
    candidates = [Candidate(ORDER, 3.0, (0.0, 0.0, 0.0)), Candidate(ORDER, 5.0, (0.3, 0.0, 0.0))]
    confirmed, reason = placement_confirmed(candidates, ORDER, 4.0, BOX)
    assert not confirmed and 'old=1' in reason and 'outside=1' in reason
    assert placement_confirmed([], ORDER, 4.0, BOX) == (False, f'칸 안에서 {ORDER} 를 못 봤다(검출 없음)')
    assert placement_confirmed([Candidate(ORDER, 5.0, (0, 0, 0))], '', 4.0, BOX)[0] is False


def test_placement_check_requires_gripper_state():
    assert dependency_problem(True, 'bool')
    assert dependency_problem(True, 'state') == ''
    assert dependency_problem(False, 'bool') == ''
