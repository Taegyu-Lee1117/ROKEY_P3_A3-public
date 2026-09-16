"""벨트 끝 픽 허가 조건. 시나리오 단계 1 "픽". ROS 를 import 하지 않는다."""


def pick_allowed(belt_stopped, pouch_stopped, amr_docked):
    """셋이 모두 참일 때만 UR5 가 벨트 끝에서 집는다."""
    return bool(belt_stopped) and bool(pouch_stopped) and bool(amr_docked)
