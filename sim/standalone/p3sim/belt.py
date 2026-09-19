"""Belt, end stop sensor and dispense rules for the pharmacy stage. No Isaac imports.

Contract v1 2.1 /pharmacy/dispense and /pharmacy/belt, 2.6 (isaac emits DISPENSED, POUCH_AT_END), 7 (20 s sim
from Dispense to at_end), scenario 4 step 1 (one pouch on the belt at a time).
"""

import math

BELT_OCCUPIED = "belt_occupied"
UNKNOWN_ORDER = "unknown_order"
NOT_READY = "not_ready"
DISPENSE_REJECTIONS = (BELT_OCCUPIED, UNKNOWN_ORDER, NOT_READY)
# Stage-only rejection when every pre-built pouch is out (on the belt or on the deck). Not one of the contract's three
# messages; requested by the operations session on 9/17 so the stage refuses instead of stopping.
POOL_EXHAUSTED = "pool_exhausted"
FIRST_EPOCH = 1  # contract 4: epochs start at 1; 0 reaches /events as stale

DISPENSED = "DISPENSED"
POUCH_AT_END = "POUCH_AT_END"
ROBOT_ID = "dispenser"


# Measured belt speed check (9/17 master02: same commit and arguments, the pouch ran at 0.24 m/s in some runs and 0.15
# in others with --belt-speed 0.15). Sampled once per pouch while it is in the middle of the belt, past the spawn
# acceleration and before the end zone.
SPEED_WINDOW = (0.40, 0.75)  # fractions of the belt length
SPEED_TOLERANCE = 0.20  # |measured / requested - 1| above this is a mismatch


def speed_sample_due(frame_x, length, window=SPEED_WINDOW):
    return window[0] * length <= frame_x <= window[1] * length


def speed_along(velocity_xyz, yaw):
    """Velocity component along the belt direction (world yaw)."""
    return velocity_xyz[0] * math.cos(yaw) + velocity_xyz[1] * math.sin(yaw)


def speed_mismatch(measured, requested, tolerance=SPEED_TOLERANCE):
    """(ratio, mismatch). A stopped belt (requested 0) has no ratio."""
    if requested <= 0:
        return float("nan"), False
    ratio = measured / requested
    return ratio, abs(ratio - 1.0) > tolerance


def speed_mismatch_error(measured, requested, ratio):
    """ERROR log text for a belt that runs at the wrong speed (no automatic correction: the cause is not known)."""
    return (f"ERROR 벨트 속도 이상: 실측 {measured:.2f} / 설정 {requested:.2f} (ratio {ratio:.1f}). "
            "이 실행의 시간 지표는 쓰지 말 것. 재기동 권장")


def at_end_detail(ratio, mismatch):
    """POUCH_AT_END detail: a memo naming a wrong belt speed so run records can be filtered; empty when normal.

    The measurement is taken mid-belt, after DISPENSED was already sent, so it rides on POUCH_AT_END."""
    return f"belt_ratio={ratio:.3f}" if mismatch else ""


def belt_frame(point, start_xyz, yaw):
    """(along, lateral, up) of a world point in the belt frame: origin at the start, x along the belt."""
    dx, dy, dz = (point[0] - start_xyz[0], point[1] - start_xyz[1], point[2] - start_xyz[2])
    cos_yaw, sin_yaw = math.cos(yaw), math.sin(yaw)
    return (cos_yaw * dx + sin_yaw * dy, -sin_yaw * dx + cos_yaw * dy, dz)


class BeltModel:
    """Belt state that the Isaac script drives with pouch observations.

    Geometry is in the belt frame: the belt top surface spans along 0..length, lateral +-width/2, and its top is
    at up = 0 (start_xyz is the top-surface point at the start). The end zone is the last end_zone_length."""

    def __init__(self, length, width, end_zone_length, settle_speed=0.01, settle_time_s=0.3, at_end_timeout_s=20.0,
                 on_belt_height=0.05, fail_closed=False):
        """fail_closed (opt-in, contract 11.1 proposal): a pouch that leaves the belt or loses its pose keeps the belt
        occupied until reset instead of freeing it."""
        if not (length > 0 and width > 0 and 0 < end_zone_length <= length):
            raise ValueError("need length > 0, width > 0 and 0 < end_zone_length <= length")
        self.length = length
        self.width = width
        self.end_zone_length = end_zone_length
        self.settle_speed = settle_speed
        self.settle_time_s = settle_time_s
        self.at_end_timeout_s = at_end_timeout_s
        self.on_belt_height = on_belt_height
        self.fail_closed = fail_closed
        self.reset()

    def reset(self):
        self.occupied = False
        self.at_end = False
        self.order_id = ""
        self.request_id = ""
        self.running = False
        self.dispensed_at = None
        self.slow_since = None
        self.timeout_reported = False
        self.lost = False  # fail_closed only: the pouch was lost; hold until reset

    def decide_dispense(self, order_id, ready, known_order, pouch_available=True):
        """Message for a Dispense call: '' when accepted, else one of DISPENSE_REJECTIONS or POOL_EXHAUSTED."""
        if not ready:
            return NOT_READY
        if not known_order:
            return UNKNOWN_ORDER
        if self.occupied:
            return BELT_OCCUPIED
        if not pouch_available:
            return POOL_EXHAUSTED
        return ""

    def is_resend(self, request_id, order_id):
        """A Dispense resend for the pouch still tracked on the belt (contract 11.2): answer accepted again, without a
        new spawn or DISPENSED. Not for a lost pouch (fail_closed keeps it occupied) and not after release."""
        return self.occupied and not self.lost and (request_id, order_id) == (self.request_id, self.order_id)

    def accept(self, request_id, order_id, now_s):
        self.occupied = True
        self.at_end = False
        self.order_id = order_id
        self.request_id = request_id
        self.running = True
        self.dispensed_at = now_s
        self.slow_since = None
        self.timeout_reported = False
        return [DISPENSED]

    def on_belt(self, frame_point):
        along, lateral, up = frame_point
        return (-0.02 <= along <= self.length + 0.02 and abs(lateral) <= self.width / 2.0 + 0.02
                and -0.02 <= up <= self.on_belt_height)

    def in_end_zone(self, frame_point):
        return frame_point[0] >= self.length - self.end_zone_length

    def observe(self, frame_point, speed, now_s):
        """Update with the pouch position (belt frame) and speed. Returns events and notes as lists of str.

        speed None = no sample received: it resets the settle timer instead of counting as stopped (contract 11.1).

        Events: POUCH_AT_END once per pouch. Notes (log only): 'stop_belt', 'pouch_left_belt', 'pouch_lost',
        'at_end_timeout'."""
        events, notes = [], []
        if not self.occupied or self.lost:
            return events, notes
        if (frame_point is None or not self.on_belt(frame_point)) and self.fail_closed:
            notes.append("pouch_lost")  # occupied and order_id stay; no pick on a pouch that is not there
            self.lost = True
            self.at_end = False
            self.running = False
            self.slow_since = None
            return events, notes
        if frame_point is None or not self.on_belt(frame_point):
            notes.append("pouch_left_belt")
            self.occupied = False
            self.at_end = False
            self.order_id = ""
            self.running = False
            self.slow_since = None
            return events, notes
        if self.running and self.in_end_zone(frame_point):
            self.running = False
            notes.append("stop_belt")
        if not self.running and not self.at_end and self.in_end_zone(frame_point):
            if speed is not None and speed <= self.settle_speed:
                if self.slow_since is None:
                    self.slow_since = now_s
                if now_s - self.slow_since >= self.settle_time_s:
                    self.at_end = True
                    events.append(POUCH_AT_END)
            else:
                self.slow_since = None
        if (not self.at_end and not self.timeout_reported and self.dispensed_at is not None
                and now_s - self.dispensed_at > self.at_end_timeout_s):
            self.timeout_reported = True
            notes.append("at_end_timeout")
        return events, notes

    def observe_held(self, frame_point):
        """The real arm holds the belt pouch. True (and the belt is freed) only once the pouch is outside the belt
        volume; while it is still over the belt, or its pose is unknown, the belt stays occupied (contract 11.1 a).

        With the stage's virtual attach the pose follows the TCP by teleport, so this is a geometric check of the
        attach, not an observed physical lift: mode sim_sensor."""
        if not self.occupied or self.lost or frame_point is None or self.on_belt(frame_point):
            return False
        self.reset()
        return True

    def state(self):
        return {"occupied": self.occupied, "at_end": self.at_end, "order_id": self.order_id}
