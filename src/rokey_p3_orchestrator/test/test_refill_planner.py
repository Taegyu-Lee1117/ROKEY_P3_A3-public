"""보충 클라이언트의 입력 → 명령 표. 캐니스터 출처는 가짜(Shelf)다. 출처별 검사는 출처가 정해진 뒤 더한다."""

import pytest

from rokey_p3_orchestrator import refill_planner as rp
from rokey_p3_orchestrator.dispenser_inventory import SLOT_A, SLOT_B, DispenserInventory, Slot
from rokey_p3_orchestrator.trip_fsm import ACCEPTED, OK, REJECTED, Cancel, Emit, SendGoal

ITEM = 'drug-amox'
OTHER = 'drug-ibu'
NEW = rp.Canister('lot-new', '2028-01-01', 5)


class Shelf:
    """가짜 출처. 캐니스터 하나를 계속 준다."""

    def __init__(self, canister=NEW, available=True):
        self._canister = canister
        self._available = available
        self.consumed_items = []

    def available(self, item_id):
        return self._available

    def canister(self, item_id, detail):
        return self._canister

    def consumed(self, item_id):
        self.consumed_items.append(item_id)


def slots(item, a, b, expiry_a='2027-01-01', expiry_b='2027-06-01'):
    return [Slot(item, SLOT_A, f'lot-{item}-a', expiry_a, a), Slot(item, SLOT_B, f'lot-{item}-b', expiry_b, b)]


def stock(a=3, b=3, threshold=1, **expiry):
    return DispenserInventory(slots(ITEM, a, b, **expiry), refill_threshold=threshold)


def send(item, slot):
    return SendGoal(rp.REFILL, {'item_id': item, 'slot': slot})


def notes(commands):
    return [c.text for c in commands if isinstance(c, rp.Note)]


# 무엇을 언제 보내나 ------------------------------------------------------

def test_threshold_request_sends_one_goal_to_the_empty_slot():
    inventory = stock(a=2, b=0)
    assert inventory.take(ITEM).events == ('REFILL_REQUESTED',)
    planner = rp.RefillPlanner(inventory, Shelf())
    assert planner.tick(0.0) == [send(ITEM, SLOT_B)]
    assert planner.tick(1.0) == []          # 한 번에 하나
    assert planner.active_item == ITEM


def test_no_empty_slot_waits_until_one_empties():
    inventory = stock(a=2, b=1, threshold=2)
    assert inventory.take(ITEM).events == ('REFILL_REQUESTED',)     # A 1, B 1
    planner = rp.RefillPlanner(inventory, Shelf())
    assert planner.tick(0.0) == []           # 덮어쓸 수 없다
    inventory.take(ITEM)                     # A 0
    assert planner.tick(0.1) == [send(ITEM, SLOT_A)]


def test_both_empty_fills_slot_a_only_and_resumes():
    inventory = stock(a=1, b=0)
    assert inventory.take(ITEM).events == ('DISPENSER_PAUSED', 'REFILL_REQUESTED')
    planner = rp.RefillPlanner(inventory, Shelf())
    assert planner.tick(0.0) == [send(ITEM, SLOT_A)]
    assert planner.result(ACCEPTED, 0.1) == []
    assert planner.result(OK, 30.0, {'lot_id': 'lot-from-arm'}) == [Emit('DISPENSER_RESUMED')]
    assert not inventory.is_paused(ITEM)
    assert inventory.refill_requests() == ()
    assert planner.tick(30.1) == []          # B 는 다음 요청 때


def test_empty_stock_from_the_file_is_refilled_without_an_event():
    planner = rp.RefillPlanner(stock(a=0, b=0), Shelf())
    assert planner.tick(0.0) == [send(ITEM, SLOT_A)]


def test_one_goal_at_a_time_in_request_order():
    inventory = DispenserInventory(slots(ITEM, 1, 0) + slots(OTHER, 1, 0))
    inventory.take(OTHER)
    inventory.take(ITEM)
    assert inventory.refill_requests() == (OTHER, ITEM)
    planner = rp.RefillPlanner(inventory, Shelf())
    assert planner.tick(0.0) == [send(OTHER, SLOT_A)]
    assert planner.tick(1.0) == []
    assert planner.result(OK, 20.0) == [Emit('DISPENSER_RESUMED')]
    assert planner.tick(20.1) == [send(ITEM, SLOT_A)]


def test_success_writes_the_canister_and_fefo_still_decides():
    shelf = Shelf()
    inventory = stock(a=0, b=2, expiry_b='2027-06-01')
    assert inventory.take(ITEM).events == ('REFILL_REQUESTED',)     # B 1 이 남았다
    planner = rp.RefillPlanner(inventory, shelf)
    assert planner.tick(0.0) == [send(ITEM, SLOT_A)]
    assert planner.result(OK, 10.0) == []    # 멈춘 적이 없어서 재개 이벤트가 없다
    slot_a = [s for s in inventory.slots(ITEM) if s.slot == SLOT_A][0]
    assert (slot_a.lot_id, slot_a.expiry, slot_a.count) == ('lot-new', '2028-01-01', 5)
    assert shelf.consumed_items == [ITEM]
    assert inventory.take(ITEM).slot == SLOT_B          # B 의 유통기한이 더 이르다
    assert inventory.take(ITEM).lot_id == 'lot-new'


@pytest.mark.parametrize(('a', 'b', 'target'), [(0, 0, SLOT_A), (1, 0, SLOT_B), (0, 1, SLOT_A), (1, 1, None)])
def test_a_slot_with_stock_is_never_the_target(a, b, target):
    assert rp.RefillPlanner(stock(a=a, b=b), Shelf()).target_slot(ITEM) == target


# 실패·시한·출처 -----------------------------------------------------------

def test_failure_keeps_the_stock_retries_after_the_delay_then_gives_up():
    inventory = stock(a=0, b=0)
    planner = rp.RefillPlanner(inventory, Shelf(), retry_delay_s=5.0, max_attempts=3)
    assert planner.tick(0.0) == [send(ITEM, SLOT_A)]
    assert len(notes(planner.result(REJECTED, 0.0))) == 1          # 서버 없음도 노드가 거부로 넣는다
    assert inventory.is_paused(ITEM)
    assert planner.tick(4.9) == []
    assert planner.tick(5.0) == [send(ITEM, SLOT_A)]
    planner.result(rp.FAILED, 10.0)
    assert planner.tick(15.0) == [send(ITEM, SLOT_A)]
    gave_up = planner.result(REJECTED, 15.0)
    assert '3/3' in notes(gave_up)[0]
    assert planner.tick(1000.0) == []
    assert inventory.is_paused(ITEM)
    assert [s.count for s in inventory.slots(ITEM)] == [0, 0]


def test_timeout_cancels_and_a_late_result_changes_nothing():
    inventory = stock(a=0, b=0)
    planner = rp.RefillPlanner(inventory, Shelf(), timeout_s=90.0)
    planner.tick(0.0)
    assert planner.tick(89.9) == []
    commands = planner.tick(90.0)
    assert commands[0] == Cancel(rp.REFILL) and len(notes(commands)) == 1
    assert planner.result(OK, 91.0) == []
    assert inventory.is_paused(ITEM)
    assert planner.tick(95.0) == [send(ITEM, SLOT_A)]


def test_nothing_is_sent_without_a_source_or_a_canister():
    assert rp.RefillPlanner(stock(a=0, b=0), source=None).tick(0.0) == []
    assert rp.RefillPlanner(stock(a=0, b=0), Shelf(available=False)).tick(0.0) == []


def test_success_without_canister_data_is_a_failure():
    inventory = stock(a=0, b=0)
    planner = rp.RefillPlanner(inventory, Shelf(canister=None))
    planner.tick(0.0)
    assert len(notes(planner.result(OK, 10.0))) == 1
    assert inventory.is_paused(ITEM)


# epoch·리셋 ---------------------------------------------------------------

def test_result_from_an_old_epoch_changes_nothing():
    inventory = stock(a=0, b=0)
    planner = rp.RefillPlanner(inventory, Shelf(), epoch=1)
    planner.tick(0.0)
    assert planner.reset(2, inventory) == [Cancel(rp.REFILL)]
    assert planner.result(OK, 10.0, epoch=1) == []
    assert inventory.is_paused(ITEM)
    assert planner.tick(10.0) == [send(ITEM, SLOT_A)]        # 새 epoch 에서 다시 본다


def test_reset_cancels_only_an_active_goal_and_forgets_given_up_items():
    planner = rp.RefillPlanner(stock(a=0, b=0), Shelf(), max_attempts=1)
    planner.tick(0.0)
    planner.result(REJECTED, 0.0)
    assert planner.tick(100.0) == []                         # 포기했다
    fresh = stock(a=0, b=0)
    assert planner.reset(2, fresh) == []                     # 활성 goal 이 없다
    assert planner.tick(100.0) == [send(ITEM, SLOT_A)]
    assert planner.reset(3, stock()) == [Cancel(rp.REFILL)]
    assert planner.tick(100.0) == []                         # 새 재고에는 요청이 없다


def test_orchestrator_never_emits_refill_done():
    inventory = stock(a=1, b=0)
    inventory.take(ITEM)
    planner = rp.RefillPlanner(inventory, Shelf())
    commands = planner.tick(0.0) + planner.result(ACCEPTED, 0.1) + planner.result(OK, 20.0) + planner.tick(20.1)
    emitted = [c.event for c in commands if isinstance(c, Emit)]
    assert emitted == ['DISPENSER_RESUMED']
