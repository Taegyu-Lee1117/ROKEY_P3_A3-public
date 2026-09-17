"""트립 FSM. ADR 0001 의 표를 순수 Python 으로 옮긴 것이다. ROS 를 import 하지 않는다.

노드는 액션 결과·상태 토픽·태그 판독·타이머 tick 을 입력으로 넣고, 돌려받은 **명령 목록**을
순서대로 실행한다. 상태·전이·이벤트·guard 는 전부 여기 있고 노드에는 배선만 있다.

ADR 의 입력 집합을 그대로 쓴다. 액션 goal 의 수락·거부도 `result` 로 들어오고 outcome 이
`accepted` 와 `rejected` 다. 서비스(`dispense`, `reset`)의 응답도 같은 입력으로 들어온다.

이벤트 순서는 계약 2.6절의 한 바퀴와 같아야 한다. 두 곳은 ADR 의 표를 그 순서에 맞춘 것이다.

- `LOAD_DONE` 은 `DOCKED_LOAD` 를 떠날 때 내고 팔의 `ARM_HOME` 은 그 뒤에 온다.
- `DEPARTED` 와 `RETURNED` 는 "주행 시작"이라 `GoToZone` goal 이 수락된 순간에 낸다.
  `RETURNED` 를 `NEXT_STOP` 전이에서 내면 `ORDER_DONE` 다음에 와야 할 `ARM_HOME` 을 앞지른다.

goal·서비스 호출마다 `Token(epoch, owner, seq)` 을 붙인다. `result`·`feedback` 은 token 을 받아 지금 기다리는
것과 다르면 버린다. 같은 epoch 안에서도 이전 goal 의 늦은 수락·결과가 현재 상태를 바꾸지 못한다.
시한이나 트립 제한으로 goal 을 cancel 하면 그 token 이 종결될 때까지(또는 cancel_wait_s wall) 대체 goal 을
보내지 않는다. token 을 안 주면(None) 지금 기다리는 것의 결과로 본다(ROS 없는 표 테스트용).
"""

from dataclasses import dataclass, field

from rokey_p3_orchestrator.order_pool import patient_tag_id, station_tag_id
from rokey_p3_orchestrator.terminal_states import ABORT, HOLD_RETURN, TIMEOUT

# 트립 상태 (ADR 0001 트립 상태 절)
IDLE = 'IDLE'
DISPATCHING = 'DISPATCHING'
DOCKED_LOAD = 'DOCKED_LOAD'
WAIT_BELT = 'WAIT_BELT'
PICKING_BELT = 'PICKING_BELT'
DEPARTING = 'DEPARTING'
TRANSIT = 'TRANSIT'
AUTHENTICATING = 'AUTHENTICATING'
DELIVERING = 'DELIVERING'
NEXT_STOP = 'NEXT_STOP'
RETURNING = 'RETURNING'
RESETTING = 'RESETTING'

# 액션·서비스. 계약 2절의 이름에서 네임스페이스를 뺀 것이고 노드가 다시 붙인다.
GO_TO_ZONE = 'go_to_zone'
PICK_POUCH = 'pick_pouch'
SCAN_TAG = 'scan_tag'
DISPENSE = 'dispense'
RESET = 'reset'

# 상태 토픽 (계약 5절 guard)
AT_HOME = 'at_home'
BASE_STOPPED = 'base_stopped'
BELT = 'belt'
HOLDING = 'holding'

# outcome. PickPouch 일곱 개는 계약 2.3절, 나머지는 노드가 붙인다.
ACCEPTED = 'accepted'
REJECTED = 'rejected'
OK = 'ok'
ARRIVED = 'arrived'
NOT_ARRIVED = 'not_arrived'
UNREADABLE = 'unreadable'
DROPPED = 'dropped'
TIMED_OUT = 'timeout'
CANCELED = 'canceled'          # 노드가 액션 wrapper status 가 CANCELED 일 때 넣는다

OWNER_TRIP = 'trip'

# 주문 상태. 앞 넷은 오케스트레이터의 주장, 뒤 셋은 종료 상태다(ADR 주문 상태 절).
ORDER_ACCEPTED = 'ACCEPTED'
ORDER_DISPENSED = 'DISPENSED'
ORDER_LOADED = 'LOADED'
ORDER_DELIVERED = 'DELIVERED'
_TERMINAL = (HOLD_RETURN, ABORT, TIMEOUT, ORDER_DELIVERED)

# 이벤트 이름. Event.msg 의 상수와 같은 문자열이다.
EVENT_REQUEST_ACCEPTED = 'REQUEST_ACCEPTED'
EVENT_AMR_DOCKED_LOAD = 'AMR_DOCKED_LOAD'
EVENT_LOAD_DONE = 'LOAD_DONE'
EVENT_DEPARTED = 'DEPARTED'
EVENT_ARRIVING = 'ARRIVING'
EVENT_ARRIVED = 'ARRIVED'
EVENT_AUTH_OK = 'AUTH_OK'
EVENT_AUTH_FAIL = 'AUTH_FAIL'
EVENT_CABINET_LOCKED = 'CABINET_LOCKED'
EVENT_ORDER_DONE = 'ORDER_DONE'
EVENT_RETURNED = 'RETURNED'
EVENT_DOCKED = 'DOCKED'
EVENT_RESET_DONE = 'RESET_DONE'

# 조제기 이벤트(DISPENSER_PAUSED·DISPENSER_RESUMED·REFILL_REQUESTED)의 Event.robot_id.
ROBOT_DISPENSER = 'dispenser'

MODE_SINGLE = 'single'
MODE_URGENT = 'urgent'
MODE_BATCH_ROOM = 'batch_room'
MODE_BATCH_WARD = 'batch_ward'

KIND_PATIENT = 'patient'
KIND_STATION = 'station'

SOURCE_BELT = 'BELT'
SOURCE_DECK = 'DECK'

REASON_PHARMACY_ONLY = 'pharmacy_only'


@dataclass(frozen=True)
class TripConfig:
    """값은 계약 7절. 노드가 파라미터로 덮어쓴다."""

    load_zone: str = 'load'
    dock_zone: str = 'dock_1'
    deck_slots: int = 5
    arriving_distance_m: float = 3.0
    goto_timeout_load_s: float = 120.0
    goto_timeout_ward_s: float = 180.0
    pick_timeout_s: float = 60.0
    scan_timeout_s: float = 30.0
    belt_timeout_s: float = 20.0
    goto_retry_delay_s: float = 5.0
    goto_max_rejects: int = 2
    dispense_retry_delay_s: float = 2.0
    dispense_max_calls: int = 3
    pick_max_attempts: int = 2
    scan_max_attempts: int = 2
    trip_limit_s: float = 600.0
    # 조제실 구간만 돈다(일정 P2, 1차 시연). 적재 뒤 정거장으로 가지 않고 도크로 복귀하고,
    # 실은 주문은 HOLD_RETURN(reason pharmacy_only) 으로 닫는다. 봉투가 상판에 남은 채 복귀한 것이 사실이다.
    pharmacy_only: bool = False
    # cancel 한 goal 이 종결될 때까지 대체 goal 을 보내지 않는 상한(wall). 계약 6절 1 의 cancel 대기와 같은 값이다.
    cancel_wait_s: float = 10.0


@dataclass(frozen=True)
class Token:
    """goal·서비스 호출 하나. owner 는 'trip'(FSM) 또는 'refill'(보충 클라이언트)."""

    epoch: int
    owner: str
    seq: int


@dataclass(frozen=True)
class Stop:
    """정거장 하나. ADR 정거장 절."""

    zone_id: str
    kind: str
    tag_id: str
    order_ids: tuple


@dataclass(frozen=True)
class SendGoal:
    """액션 goal 을 보낸다."""

    action: str
    goal: dict
    # 명령 표(ADR)의 같음 비교에는 넣지 않는다. 식별은 노드와 result 입력이 쓴다.
    token: Token = field(default=None, compare=False)


@dataclass(frozen=True)
class Cancel:
    """활성 goal 을 취소한다. token 이 있으면 그 goal 만."""

    action: str
    token: Token = field(default=None, compare=False)


@dataclass(frozen=True)
class Call:
    """서비스를 부른다."""

    service: str
    request: dict
    token: Token = field(default=None, compare=False)


@dataclass(frozen=True)
class Emit:
    """Event 를 발행한다."""

    event: str
    request_id: str = ''
    order_id: str = ''
    # 비우면 노드의 robot_id. 조제기 이벤트는 ROBOT_DISPENSER 다(Event.msg robot_id 주석).
    robot_id: str = ''


@dataclass(frozen=True)
class OrderState:
    """OrderStatus 를 발행한다."""

    order_id: str
    state: str
    reason: str = ''


@dataclass(frozen=True)
class Finish:
    """Deliver 결과를 돌려준다. aborted 는 리셋으로 끊긴 경우다."""

    success: bool
    aborted: bool = False


@dataclass
class _Order:
    order_id: str
    patient_id: str
    item_id: str
    state: str = ORDER_ACCEPTED
    reason: str = ''
    slot: int = -1


@dataclass
class _Trip:
    request_id: str = ''
    mode: str = MODE_SINGLE
    orders: dict = field(default_factory=dict)
    sequence: tuple = ()
    stops: tuple = ()
    stop_index: int = 0
    started_s: float = 0.0
    arriving_emitted: bool = False


class TripFsm:
    """한 AMR 에 인스턴스 하나. Deliver goal 하나가 트립 하나다."""

    def __init__(self, config=None, inventory=None, patient_beds=None):
        self.config = config or TripConfig()
        # 노드가 리셋 때 새 재고로 갈아 끼운다(계약 6절 3).
        self.inventory = inventory
        self._patient_beds = dict(patient_beds or {})
        self._states = {}
        self._last_tag = ''
        self._now = 0.0
        self._wall = None
        self._version = 0
        self._epoch = 1
        self._seq = 0
        self._expected = {}          # 액션·서비스 이름 → 지금 기다리는 token
        self._draining = {}          # cancel 한 token → 종결을 기다리는 wall 상한(None 이면 상한 모름)
        self.state = IDLE
        self._entered = True
        self._trip = _Trip()
        self._clear_trip()

    # 조회 ---------------------------------------------------------------

    @property
    def request_id(self):
        """진행 중인 요청 ID. 없으면 빈 문자열."""
        return self._trip.request_id

    @property
    def busy(self):
        """트립이 진행 중인가. v1 은 한 번에 하나다(계약 2.5절)."""
        return self.state != IDLE

    def order_states(self):
        """주문 ID → 지금 상태. Deliver 결과를 만들 때 쓴다."""
        return {oid: order.state for oid, order in self._trip.orders.items()}

    def order_reasons(self):
        """주문 ID → 이유."""
        return {oid: order.reason for oid, order in self._trip.orders.items()}

    def stops(self):
        """이 트립의 정거장 순서."""
        return self._trip.stops

    def accepts(self, request):
        """계약 2.5절 수락 조건 중 FSM 이 아는 것. 나머지(중복 ID·풀·zone)는 노드가 본다."""
        if self.busy or not request.get('orders'):
            return False
        return self._build_stops(request) is not None

    # 입력 ---------------------------------------------------------------

    def request(self, request):
        """Deliver goal 하나. 거부하면 빈 목록이다(이벤트 없음, 지표 분모에 안 들어간다)."""
        if not self.accepts(request):
            return []
        self._start_trip(request)
        out = [Emit(EVENT_REQUEST_ACCEPTED, self._trip.request_id)]
        out += [OrderState(oid, ORDER_ACCEPTED) for oid in self._trip.sequence]
        self._goto(DISPATCHING)
        return out + self._pump()

    def state_update(self, name, value, fresh):
        """at_home, base_stopped, belt, holding 의 최신값과 신선도. 신선도는 노드가 wall 로 잰다."""
        self._states[name] = (value, bool(fresh))
        return self._pump()

    def tag(self, tag_id, kind='', stamp=0.0):
        """tag_reads 한 건. ScanTag 결과에 tag_id 가 없을 때 쓴다."""
        self._last_tag = tag_id
        return []

    def feedback(self, action, distance_remaining, token=None):
        """GoToZone 피드백. 긴급만 ARRIVING 을 한 번 낸다. 이전 goal 의 피드백은 버린다."""
        if token is not None and self._expected.get(action) != token:
            return []
        if action != GO_TO_ZONE or self.state != TRANSIT:
            return []
        if self._trip.mode != MODE_URGENT or self._trip.arriving_emitted:
            return []
        if distance_remaining > self.config.arriving_distance_m:
            return []
        self._trip.arriving_emitted = True
        return [Emit(EVENT_ARRIVING, self._trip.request_id)]

    def tick(self, now_sim, now_wall=None):
        """타임아웃 판정. 타임아웃은 sim time 이다(계약 4절)."""
        self._now = float(now_sim)
        if now_wall is not None:
            self._wall = float(now_wall)
        if self.state in (IDLE, RESETTING):
            return []
        out = []
        limit = self._trip.started_s + self.config.trip_limit_s
        if self._now >= limit and self.state != RETURNING:
            out += self._close_all(TIMEOUT, 'trip_limit')
            out += self._cancel_pending()
            self._goto(RETURNING)
            return out + self._pump()
        if self._pending is not None and self._deadline is not None and self._now >= self._deadline:
            pending = self._pending
            out += self._cancel_pending()
            return out + self._handle_result(pending, TIMED_OUT, {})
        return out + self._pump()

    def reset(self, epoch):
        """리셋 barrier 진입. 활성 goal 을 취소하고 Deliver goal 을 abort 한다(계약 6절 1-2)."""
        out = []
        if self._pending is not None:
            out.append(Cancel(self._pending, token=self._expected.get(self._pending)))
        if self._trip.request_id:
            out.append(Finish(success=False, aborted=True))
        self._clear_trip()
        # 새 epoch 의 token 만 받는다. 이전 epoch 의 goal 종결은 노드가 추적한다.
        self._epoch = int(epoch)
        self._expected.clear()
        self._draining.clear()
        self.state = RESETTING
        self._entered = True
        out.append(Call(RESET, {'epoch': int(epoch)}, token=self._issue(RESET)))
        return out

    def result(self, action, outcome, detail=None, token=None):
        """액션 수락·거부·결과 또는 서비스 응답 하나. token 이 지금 기다리는 것과 다르면 버린다."""
        detail = detail or {}
        if token is not None:
            if token in self._draining:
                if outcome != ACCEPTED:
                    del self._draining[token]          # cancel 한 goal 이 끝났다. 막아 둔 대체 goal 을 보낸다
                    return self._pump()
                return []
            if self._expected.get(action) != token:
                return []          # 같은 epoch 의 이전 goal·호출이다
        if self.state == RESETTING:
            if action == RESET and outcome == OK:
                self._expected.pop(RESET, None)
                self._goto(IDLE)
                return [Emit(EVENT_RESET_DONE)] + self._pump()
            return []          # 리셋 중에 들어온 이전 epoch 의 결과는 버린다(계약 4절)
        return self._handle_result(action, outcome, detail)

    def _handle_result(self, action, outcome, detail):
        if action in (DISPENSE, RESET) or outcome != ACCEPTED:
            self._expected.pop(action, None)
        if action in (GO_TO_ZONE, PICK_POUCH, SCAN_TAG):
            if outcome == ACCEPTED:
                return self._on_accepted(action)
            self._pending = None
            self._deadline = None
        handler = self._RESULT.get((self.state, action))
        if handler is None:
            return []          # 이 상태가 기다리지 않는 결과는 버린다
        return handler(self, outcome, detail) + self._pump()

    # 명령을 만드는 내부 ----------------------------------------------------

    def _on_accepted(self, action):
        if action != GO_TO_ZONE:
            return []
        if self.state == DEPARTING:
            self._goto(TRANSIT)
            return [Emit(EVENT_DEPARTED, self._trip.request_id)] + self._pump()
        if self.state == RETURNING and not self._returned_emitted:
            self._returned_emitted = True
            return [Emit(EVENT_RETURNED, self._trip.request_id)]
        return []

    def _clear_trip(self):
        self._trip = _Trip()
        self._pending = None
        self._deadline = None
        self._belt_deadline = None
        self._retry_at = None
        self._current_order = ''
        self._goto_rejects = 0
        self._dispense_calls = 0
        self._pick_attempts = 0
        self._scan_attempts = 0
        self._taken = set()
        self._next_slot = 0
        self._returned_emitted = False

    def _start_trip(self, request):
        self._clear_trip()
        orders = {}
        sequence = []
        for row in request['orders']:
            orders[row['order_id']] = _Order(order_id=row['order_id'],
                                             patient_id=row.get('patient_id', ''),
                                             item_id=row.get('item_id', ''))
            sequence.append(row['order_id'])
        self._trip = _Trip(request_id=request.get('request_id', ''),
                           mode=request.get('mode', MODE_SINGLE),
                           orders=orders, sequence=tuple(sequence),
                           stops=self._build_stops(request), started_s=self._now)

    def _build_stops(self, request):
        """ADR 정거장 절. 만들 수 없으면 None 이고 그때는 요청을 거부한다."""
        mode = request.get('mode', MODE_SINGLE)
        orders = list(request.get('orders') or ())
        destination = request.get('destination_id', '')
        if mode == MODE_BATCH_WARD:
            if not destination:
                return None
            return (Stop(destination, KIND_STATION, station_tag_id(destination),
                         tuple(row['order_id'] for row in orders)),)
        if mode in (MODE_SINGLE, MODE_URGENT):
            if len(orders) != 1:
                return None
            row = orders[0]
            zone = self._patient_beds.get(row.get('patient_id', ''), destination)
            if not zone:
                return None
            return (Stop(zone, KIND_PATIENT, patient_tag_id(row.get('patient_id', '')),
                         (row['order_id'],)),)
        if mode == MODE_BATCH_ROOM:
            grouped = []
            index = {}
            for row in orders:
                bed = self._patient_beds.get(row.get('patient_id', ''))
                if not bed:
                    return None
                if bed not in index:
                    index[bed] = len(grouped)
                    grouped.append((bed, row.get('patient_id', ''), []))
                grouped[index[bed]][2].append(row['order_id'])
            return tuple(Stop(bed, KIND_PATIENT, patient_tag_id(patient), tuple(ids))
                         for bed, patient, ids in grouped)
        return None

    def _goto(self, state):
        # 같은 상태로 다시 들어가는 전이도 있다(다음 주문). _version 이 그것을 구분한다.
        self.state = state
        self._entered = False
        self._version += 1

    def _pump(self):
        out = []
        for _ in range(64):
            if self._entered:
                break
            version = self._version
            commands = self._ENTRY[self.state](self)
            if commands is None:
                break              # guard 미충족. 다음 입력이나 tick 에서 다시 본다
            out += commands
            if self._version == version:
                self._entered = True
        return out

    # 상태별 진입 ----------------------------------------------------------

    def _value(self, name):
        value, fresh = self._states.get(name, (None, False))
        return value if fresh else None

    def _guard(self, name):
        """계약 5절: 값이 true 이고 1.0 s 안에 받은 것일 때만 허용. unknown 이면 기다린다."""
        return bool(self._value(name))

    def _belt(self):
        value = self._value(BELT)
        return value if isinstance(value, dict) else None

    def _enter_idle(self):
        return []

    def _enter_dispatching(self):
        if not self._drained() or not self._guard(AT_HOME) or self._waiting_retry():
            return None
        return self._send_goto(self.config.load_zone, self.config.goto_timeout_load_s)

    def _enter_docked_load(self):
        order_id = self._next_undispensed()
        if order_id is None:
            self._goto(DEPARTING)
            return [Emit(EVENT_LOAD_DONE, self._trip.request_id)]
        belt = self._belt()
        if belt is not None and belt.get('occupied') and self._closed(belt.get('order_id')):
            # 이 트립에서 이미 끝난 주문(픽 실패 ABORT 등)의 봉투가 벨트에 남았다. 치울 주체가 없어서
            # 기다려도 안 풀린다. 성공한 픽 직후에는 그 주문이 LOADED 라 여기에 걸리지 않는다.
            return self._belt_blocked()
        if belt is None or belt.get('occupied') or self._waiting_retry() or not self._drained():
            return None
        out = []
        order = self._trip.orders[order_id]
        if self.inventory is not None and order_id not in self._taken:
            take = self.inventory.take(order.item_id)
            out += [Emit(name, self._trip.request_id, order_id, ROBOT_DISPENSER) for name in take.events]
            if not take.ok:
                out += self._close_order(order_id, ABORT, take.reason)
                self._goto(DOCKED_LOAD)
                return out
            self._taken.add(order_id)
        self._current_order = order_id
        self._dispense_calls += 1
        return out + [Call(DISPENSE, {'request_id': self._trip.request_id, 'order_id': order_id},
                           token=self._issue(DISPENSE))]

    def _enter_wait_belt(self):
        belt = self._belt()
        if belt and belt.get('at_end') and belt.get('order_id') == self._current_order:
            self._goto(PICKING_BELT)
            return []
        if self._belt_deadline is not None and self._now >= self._belt_deadline:
            return self._belt_timed_out(belt)
        return None

    def _enter_picking_belt(self):
        belt = self._belt()
        if not self._drained() or not self._guard(BASE_STOPPED):
            return None
        if not belt or not belt.get('at_end') or belt.get('order_id') != self._current_order:
            return None
        order = self._trip.orders[self._current_order]
        if order.slot < 0:
            if self._next_slot >= self.config.deck_slots:
                # 상판 칸이 없다. 실을 자리가 없으면 그 주문은 여기서 끝난다.
                out = self._close_order(order.order_id, ABORT, 'deck_full')
                self._goto(DOCKED_LOAD)
                return out
            order.slot = self._next_slot
        self._pick_attempts += 1
        self._pending = PICK_POUCH
        self._deadline = self._now + self.config.pick_timeout_s
        return [SendGoal(PICK_POUCH, {'order_id': order.order_id, 'source': SOURCE_BELT,
                                      'target_slot': order.slot}, token=self._issue(PICK_POUCH))]

    def _enter_departing(self):
        if self.config.pharmacy_only:
            # 정상 적재와 벨트 막힘 둘 다 LOAD_DONE 을 낸 뒤 여기로 온다. 닫는 것을 at_home 을
            # 기다리기 전에 해야 ORDER_DONE 이 팔의 ARM_HOME 보다 앞에 온다.
            out = []
            for order_id in self._loaded():
                out += self._close_order(order_id, HOLD_RETURN, REASON_PHARMACY_ONLY)
            self._goto(RETURNING)
            return out
        stop = self._current_stop()
        if stop is None:
            self._goto(RETURNING)
            return []
        if not self._drained() or not self._guard(AT_HOME) or self._waiting_retry():
            return None
        return self._send_goto(stop.zone_id, self.config.goto_timeout_ward_s)

    def _enter_transit(self):
        return []

    def _enter_authenticating(self):
        stop = self._current_stop()
        if stop is None:
            self._goto(NEXT_STOP)
            return []
        if not self._drained() or not self._guard(BASE_STOPPED):
            # 계약 5절의 팔 동작 guard 는 PickPouch 와 ScanTag 둘 다다. ADR 표의
            # AUTHENTICATING 칸에는 안 적혀 있지만 계약이 "보내기 전에 같은 조건을 본다"고 한다.
            # 이게 없으면 도착 직후 base/stopped 가 아직 true 로 안 온 사이에 goal 이 나가고
            # 팔이 인터락으로 거절한다.
            return None
        self._scan_attempts += 1
        self._pending = SCAN_TAG
        self._deadline = self._now + self.config.scan_timeout_s
        return [SendGoal(SCAN_TAG, {'kind': stop.kind, 'zone_id': stop.zone_id}, token=self._issue(SCAN_TAG))]

    def _enter_delivering(self):
        order_id = self._next_at_stop()
        if order_id is None:
            self._goto(NEXT_STOP)
            return []
        if not self._drained() or not self._guard(BASE_STOPPED):
            return None
        self._current_order = order_id
        self._pick_attempts += 1
        self._pending = PICK_POUCH
        self._deadline = self._now + self.config.pick_timeout_s
        return [SendGoal(PICK_POUCH, {'order_id': order_id, 'source': SOURCE_DECK,
                                      'target_slot': -1}, token=self._issue(PICK_POUCH))]

    def _enter_next_stop(self):
        self._trip.stop_index += 1
        self._trip.arriving_emitted = True   # ARRIVING 은 트립마다 한 번이다
        self._scan_attempts = 0
        self._pick_attempts = 0
        self._goto(DEPARTING if self._current_stop() is not None else RETURNING)
        return []

    def _enter_returning(self):
        if not self._drained() or not self._guard(AT_HOME) or self._waiting_retry():
            return None
        return self._send_goto(self.config.dock_zone, self.config.goto_timeout_load_s)

    def _enter_resetting(self):
        return []

    _ENTRY = {
        IDLE: _enter_idle,
        DISPATCHING: _enter_dispatching,
        DOCKED_LOAD: _enter_docked_load,
        WAIT_BELT: _enter_wait_belt,
        PICKING_BELT: _enter_picking_belt,
        DEPARTING: _enter_departing,
        TRANSIT: _enter_transit,
        AUTHENTICATING: _enter_authenticating,
        DELIVERING: _enter_delivering,
        NEXT_STOP: _enter_next_stop,
        RETURNING: _enter_returning,
        RESETTING: _enter_resetting,
    }

    # 결과 처리 ------------------------------------------------------------

    def _result_dispatching(self, outcome, detail):
        if outcome == ARRIVED:
            self._goto_rejects = 0
            self._goto(DOCKED_LOAD)
            return [Emit(EVENT_AMR_DOCKED_LOAD, self._trip.request_id)]
        if outcome == REJECTED:
            return self._goto_rejected(DISPATCHING)
        return self._give_up_all('goto_' + outcome)

    def _result_docked_load(self, outcome, detail):
        order_id = self._current_order
        if outcome == ACCEPTED:
            self._dispense_calls = 0
            self._retry_at = None
            self._belt_deadline = self._now + self.config.belt_timeout_s
            self._trip.orders[order_id].state = ORDER_DISPENSED
            self._goto(WAIT_BELT)
            return [OrderState(order_id, ORDER_DISPENSED)]
        if self._dispense_calls < self.config.dispense_max_calls:
            self._retry_at = self._now + self.config.dispense_retry_delay_s
            self._goto(DOCKED_LOAD)
            return []
        self._dispense_calls = 0
        self._retry_at = None
        out = self._close_order(order_id, ABORT, detail.get('message') or 'dispense_failed')
        self._goto(DOCKED_LOAD)
        return out

    def _result_picking_belt(self, outcome, detail):
        order_id = self._current_order
        if outcome == OK:
            self._pick_attempts = 0
            self._next_slot += 1
            self._trip.orders[order_id].state = ORDER_LOADED
            self._goto(DOCKED_LOAD)
            return [OrderState(order_id, ORDER_LOADED)]
        if outcome != DROPPED and self._pick_attempts < self.config.pick_max_attempts:
            self._goto(PICKING_BELT)
            return []
        self._pick_attempts = 0
        out = self._close_order(order_id, ABORT, outcome)
        self._goto(DOCKED_LOAD)
        return out

    def _result_departing(self, outcome, detail):
        if outcome == REJECTED:
            return self._goto_rejected(DEPARTING)
        return self._give_up_all('goto_' + outcome)

    def _result_transit(self, outcome, detail):
        if outcome == ARRIVED:
            self._goto_rejects = 0
            self._goto(AUTHENTICATING)
            return [Emit(EVENT_ARRIVED, self._trip.request_id)]
        return self._give_up_all('transit_' + outcome)

    def _result_authenticating(self, outcome, detail):
        stop = self._current_stop()
        if outcome == OK:
            tag_id = detail.get('tag_id') or self._last_tag
            if stop is not None and tag_id == stop.tag_id:
                self._scan_attempts = 0
                self._goto(DELIVERING)
                return [Emit(EVENT_AUTH_OK, self._trip.request_id)]
            return self._auth_failed('auth_mismatch')
        if self._scan_attempts < self.config.scan_max_attempts:
            self._goto(AUTHENTICATING)
            return []
        return self._auth_failed('tag_unreadable')

    def _result_delivering(self, outcome, detail):
        order_id = self._current_order
        if outcome == OK:
            self._pick_attempts = 0
            out = [Emit(EVENT_CABINET_LOCKED, self._trip.request_id, order_id)]
            out += self._close_order(order_id, ORDER_DELIVERED)
            self._goto(DELIVERING)
            return out
        if outcome != DROPPED and self._pick_attempts < self.config.pick_max_attempts:
            self._goto(DELIVERING)
            return []
        self._pick_attempts = 0
        state = ABORT if outcome == DROPPED else HOLD_RETURN
        out = self._close_order(order_id, state, outcome)
        self._goto(DELIVERING)
        return out

    def _result_returning(self, outcome, detail):
        out = [Emit(EVENT_DOCKED, self._trip.request_id)] if outcome == ARRIVED else []
        return out + self._finish()

    _RESULT = {
        (DISPATCHING, GO_TO_ZONE): _result_dispatching,
        (DOCKED_LOAD, DISPENSE): _result_docked_load,
        (PICKING_BELT, PICK_POUCH): _result_picking_belt,
        (DEPARTING, GO_TO_ZONE): _result_departing,
        (TRANSIT, GO_TO_ZONE): _result_transit,
        (AUTHENTICATING, SCAN_TAG): _result_authenticating,
        (DELIVERING, PICK_POUCH): _result_delivering,
        (RETURNING, GO_TO_ZONE): _result_returning,
    }

    # 되풀이되는 조각 -------------------------------------------------------

    def _send_goto(self, zone_id, timeout_s):
        self._retry_at = None
        self._pending = GO_TO_ZONE
        self._deadline = self._now + timeout_s
        return [SendGoal(GO_TO_ZONE, {'zone_id': zone_id}, token=self._issue(GO_TO_ZONE))]

    def _issue(self, name):
        """새 token 을 만들고 그 이름으로 기다린다. 이전 token 은 이제 기다리지 않는다."""
        self._seq += 1
        token = Token(self._epoch, OWNER_TRIP, self._seq)
        self._expected[name] = token
        return token

    def _cancel_pending(self):
        """기다리던 goal 을 cancel 한다. 그 token 이 종결될 때까지(또는 cancel_wait_s wall) 대체 goal 을 막는다."""
        if self._pending is None:
            return []
        action = self._pending
        token = self._expected.pop(action, None)
        self._pending = None
        self._deadline = None
        if token is None:
            return [Cancel(action)]
        self._draining[token] = None if self._wall is None else self._wall + self.config.cancel_wait_s
        return [Cancel(action, token=token)]

    def _drained(self):
        """cancel 한 goal 이 모두 종결됐는가. wall 상한이 지난 것은 더 기다리지 않는다."""
        if self._wall is not None:
            for token, until in list(self._draining.items()):
                if until is not None and self._wall >= until:
                    del self._draining[token]
        return not self._draining

    def _waiting_retry(self):
        return self._retry_at is not None and self._now < self._retry_at

    def _goto_rejected(self, state):
        """계약 5절: 거부되면 5 s 뒤 1회 더. 그래도 거부면 남은 주문을 HOLD_RETURN 으로 닫는다."""
        self._goto_rejects += 1
        if self._goto_rejects >= self.config.goto_max_rejects:
            return self._give_up_all('goto_rejected')
        self._retry_at = self._now + self.config.goto_retry_delay_s
        self._goto(state)
        return []

    def _give_up_all(self, reason):
        out = self._close_all(HOLD_RETURN, reason)
        self._goto(RETURNING)
        return out

    def _auth_failed(self, reason):
        self._scan_attempts = 0
        out = [Emit(EVENT_AUTH_FAIL, self._trip.request_id)]
        for order_id in self._orders_at_stop():
            out += self._close_order(order_id, HOLD_RETURN, reason)
        self._goto(NEXT_STOP)
        return out

    def _belt_timed_out(self, belt):
        self._belt_deadline = None
        out = self._close_order(self._current_order, ABORT, 'belt_timeout')
        if belt and belt.get('occupied'):
            return out + self._belt_blocked()
        self._goto(DOCKED_LOAD)
        return out

    def _belt_blocked(self):
        """벨트가 막혔다. 남은 미배출 주문을 더 기다리지 않고 실은 것만 싣고 떠난다."""
        out = []
        for order_id in self._undispensed():
            out += self._close_order(order_id, ABORT, 'belt_blocked')
        out.append(Emit(EVENT_LOAD_DONE, self._trip.request_id))
        self._goto(DEPARTING)
        return out

    def _closed(self, order_id):
        """이 트립의 주문이고 이미 종료 상태인가. 모르는 ID 는 False 다."""
        order = self._trip.orders.get(order_id)
        return order is not None and order.state in _TERMINAL

    def _close_order(self, order_id, state, reason=''):
        """주문을 닫고 ORDER_DONE 을 낸다. DELIVERED 도 오케스트레이터에게는 끝이다."""
        order = self._trip.orders[order_id]
        order.state = state
        order.reason = reason
        return [OrderState(order_id, state, reason),
                Emit(EVENT_ORDER_DONE, self._trip.request_id, order_id)]

    def _close_all(self, state, reason):
        out = []
        for order_id in self._trip.sequence:
            current = self._trip.orders[order_id].state
            if current in _TERMINAL:
                continue
            # HOLD_RETURN 은 봉투가 상판 칸에 있는 주문만이다(ADR 주문 상태 절). 아직 안 실은
            # 주문(ACCEPTED·DISPENSED)은 같은 이유로 ABORT 다. TIMEOUT 은 그대로 둔다.
            closing = ABORT if state == HOLD_RETURN and current != ORDER_LOADED else state
            out += self._close_order(order_id, closing, reason)
        return out

    def _finish(self):
        states = self.order_states()
        success = bool(states) and all(s == ORDER_DELIVERED for s in states.values())
        self._goto(IDLE)
        return [Finish(success)]

    def _undispensed(self):
        return [oid for oid in self._trip.sequence
                if self._trip.orders[oid].state == ORDER_ACCEPTED]

    def _next_undispensed(self):
        pending = self._undispensed()
        return pending[0] if pending else None

    def _loaded(self):
        return [oid for oid in self._trip.sequence
                if self._trip.orders[oid].state == ORDER_LOADED]

    def _current_stop(self):
        """남은 정거장 중 실은 주문이 있는 첫 곳."""
        loaded = set(self._loaded())
        for index in range(self._trip.stop_index, len(self._trip.stops)):
            stop = self._trip.stops[index]
            if loaded.intersection(stop.order_ids):
                self._trip.stop_index = index
                return stop
        return None

    def _orders_at_stop(self):
        stop = self._current_stop()
        if stop is None:
            return []
        return [oid for oid in stop.order_ids if self._trip.orders[oid].state == ORDER_LOADED]

    def _next_at_stop(self):
        pending = self._orders_at_stop()
        return pending[0] if pending else None
