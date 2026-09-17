"""status_monitor 화면(status_view). ROS 없이 돈다. 한글 폭은 맞추지 않는다(고정폭·한 글자 한 칸 가정)."""

from rokey_p3_orchestrator import status_view as view


def event(name, epoch=1, stamp=0.0, request_id='', order_id='', robot_id='amr_1', detail=''):
    return {'stamp': stamp, 'epoch': epoch, 'name': name, 'request_id': request_id, 'order_id': order_id,
            'robot_id': robot_id, 'detail': detail}


def order(state, request_id='r001-0001', order_id='ord-0001', reason=''):
    return {'request_id': request_id, 'order_id': order_id, 'state': state, 'reason': reason}


def section(lines, title):
    """제목 줄부터 빈 줄 전까지."""
    start = next(i for i, line in enumerate(lines) if line.startswith(title))
    end = next((i for i in range(start + 1, len(lines)) if lines[i] == ''), len(lines))
    return lines[start:end]


def test_empty_state_shows_every_section_with_placeholders():
    lines = view.render(view.StatusModel(), now=100.0)
    assert lines[0] == 'P3 status_monitor  epoch 0  sim -, /clock never'
    assert lines[1] == 'trip (estimated from events): -'
    assert section(lines, 'ORDERS')[1:] == ['  (none)']
    assert section(lines, 'DISPENSER')[1:] == ['  (no status yet)']
    assert section(lines, 'INTERLOCK')[1:] == [f'  {label:<16} unknown (never)' for _, label in view.SIGNALS]
    assert section(lines, 'EVENTS')[1:] == ['  (none)']
    assert not any('evaluator' in line for line in lines)


def test_signals_and_clock_go_unknown_after_their_wall_limits():
    model = view.StatusModel()
    model.note_clock(42.5, wall=10.0)
    model.note_signal('arm_at_home', True, wall=10.0)
    model.note_signal('belt', {'occupied': True, 'at_end': True, 'order_id': 'ord-0002'}, wall=10.0)

    fresh = view.render(model, now=11.0)
    assert 'sim 42.5 s, /clock ok (age 1.0 s)' in fresh[0]
    signals = section(fresh, 'INTERLOCK')
    assert signals[1] == '  arm/at_home      True  (1.0 s)'
    assert signals[4] == '  belt             occupied=True at_end=True order_id=ord-0002  (1.0 s)'
    assert signals[2] == '  base/stopped     unknown (never)'

    stale = view.render(model, now=12.1)
    assert 'sim 42.5 s, /clock STOPPED (age 2.1 s)' in stale[0]
    signals = section(stale, 'INTERLOCK')
    assert signals[1] == '  arm/at_home      unknown (age 2.1 s)'
    assert signals[4] == '  belt             unknown (age 2.1 s)'
    assert '/clock ok' in view.render(model, now=12.0)[0]                 # 2.0 s 까지는 멈춤이 아니다
    assert 'unknown' not in section(view.render(model, now=11.0), 'INTERLOCK')[1]


def test_reset_boundary_draws_separators_and_keeps_late_orders_in_their_epoch():
    model = view.StatusModel()
    model.note_event(event('REQUEST_ACCEPTED', 1, 3.0, 'r001-0001'))
    model.note_order(order('IN_PROGRESS'))
    model.note_event(event('ORDER_DONE', 1, 9.0, 'r001-0001', 'ord-0001'))
    model.note_event(event('RESET_BEGIN', 2, 9.0, robot_id='amr_1'))
    model.note_order(order('ABORT', reason='reset_interrupted'))           # 늦게 온 이전 요청의 상태
    model.note_event(event('RESET_DONE', 2, 0.5, detail='drain_timeout'))
    model.note_event(event('REQUEST_ACCEPTED', 2, 4.0, 'r002-0001'))
    model.note_order(order('ACCEPTED', 'r002-0001', 'ord-0002'))

    lines = view.render(model, now=0.0)
    assert lines[0].startswith('P3 status_monitor  epoch 2 ')
    assert lines[1] == 'trip (estimated from events): 적재 위치로 이동 <- REQUEST_ACCEPTED'
    events = section(lines, 'EVENTS')
    assert '  ---- RESET_BEGIN epoch 2 ----' in events
    assert '  ---- RESET_DONE epoch 2 drain_timeout ----' in events
    orders = section(lines, 'ORDERS')
    assert orders[2].startswith('      2  r002-0001    ord-0002   ACCEPTED')
    assert orders[3].startswith('  *   1  r001-0001    ord-0001   ABORT        reset_interrupted')
    assert orders[-1] == '  * = request from an earlier epoch'


def test_long_lists_and_details_are_cut():
    model = view.StatusModel()
    for index in range(20):
        model.note_event(event('PICK_ATTEMPT', 1, float(index), detail='x' * 100))
    for index in range(11):
        model.note_order(order('ACCEPTED', f'r001-{index + 1:04d}', f'ord-{index + 1:04d}'))
    lines = view.render(model, now=0.0)
    events = section(lines, 'EVENTS')
    assert len(events) == 1 + view.MAX_EVENTS
    assert events[1].startswith('       8.00')                              # 앞의 8건은 밀려났다
    assert events[-1].endswith('x' * (view.DETAIL_WIDTH - 2) + '..')
    orders = section(lines, 'ORDERS')
    assert len(orders) == 2 + view.MAX_ORDERS + 1
    assert 'r001-0011' in orders[2] and orders[-1] == '  .. 3 older rows hidden'


def test_trip_phase_ignores_dispenser_and_refill_events():
    model = view.StatusModel()
    model.note_event(event('LOAD_DONE', 1, 5.0, 'r001-0001'))
    model.note_event(event('REFILL_REQUESTED', 1, 6.0, robot_id='dispenser'))
    model.note_event(event('REFILL_DONE', 1, 7.0, robot_id='m0609'))
    assert view.render(model, now=0.0)[1] == 'trip (estimated from events): 적재 끝 <- LOAD_DONE'


def test_dispenser_shows_both_slots_active_lot_and_paused_items():
    model = view.StatusModel()
    model.note_dispenser({
        'slots': [
            {'item_id': 'drug-amox', 'slot': 0, 'lot_id': 'lot-amox-01', 'count': 4, 'active': True},
            {'item_id': 'drug-amox', 'slot': 1, 'lot_id': 'lot-amox-02', 'count': 5, 'active': False},
            {'item_id': 'drug-ibu', 'slot': 0, 'lot_id': '', 'count': 0, 'active': False},
        ],
        'paused_item_ids': ['drug-ibu'], 'queue_length': 1, 'belt_occupied': False,
    }, wall=3.0)
    dispenser = section(view.render(model, now=3.5), 'DISPENSER')
    assert dispenser[0] == 'DISPENSER (/pharmacy/dispenser/status)  age 0.5 s  queue 1  belt_occupied False'
    assert dispenser[1] == '  drug-amox    A* lot-amox-01    x4    B  lot-amox-02    x5  '
    assert dispenser[2] == '  drug-ibu     A                 x0    B: -  PAUSED'


def test_evaluator_column_only_with_the_option():
    model = view.StatusModel()
    model.note_order(order('DELIVERED'))
    model.note_cabinet('ord-0001', 'bed_a1/cabinet', True)
    model.note_cabinet('ord-0009', 'bed_a2/cabinet', False)
    assert '[' not in ''.join(section(view.render(model, now=0.0), 'ORDERS'))
    lines = view.render(model, 0.0, {'with_evaluator': True})
    assert lines[2].startswith('evaluator: /evaluator/cabinet subscribed')
    assert section(lines, 'ORDERS')[2].endswith('[bed_a1/cabinet]')
    assert model.observed == {'ord-0001': 'bed_a1/cabinet'}


def test_options_and_frame():
    options = view.parse_options([])
    assert (options.once, options.no_clear, options.with_evaluator, options.robot_id) == (False, False, False, 'amr_1')
    options = view.parse_options(['--once', '--no-clear', '--with-evaluator', '--robot-id', 'amr_2'])
    assert (options.once, options.no_clear, options.with_evaluator, options.robot_id) == (True, True, True, 'amr_2')
    assert view.frame(['a', 'b'], clear=True) == '\x1b[H\x1b[2Ja\nb\n'
    assert view.frame(['a'], clear=False) == '=' * 60 + '\na\n'
