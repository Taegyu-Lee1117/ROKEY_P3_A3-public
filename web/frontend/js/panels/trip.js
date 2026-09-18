// 현재 트립: 모드 배지, request_id, 목적지, 단계, 주문(봉투)별 상태.
// orchestrator 는 동시에 한 트립만 받으므로(api.md §1) 한 장을 크게 그린다.
import { el, replace, emptyNote } from '../dom.js';
import {
  modeInfo, isUrgent, orderState, isBadOrder, isPharmacySegmentDone, isPharmacyLapDone,
  PHASE_TRACK, RESET_PHASES, trackIndex, phaseText, DEMO_ZONE,
  simClock, simStamp, UNKNOWN,
} from '../format.js';

/** 값을 못 얻은 칸. 빈칸과 구분되게 점선 회색으로. */
const unknownCell = (title) => el('span', { class: 'unknown', title: title || '외부 관찰로 얻을 수 없는 값', text: UNKNOWN });

/**
 * 단계 스텝퍼.
 * 글자는 status_view.py 의 한글 원문(phase_label)을 그대로 쓴다 — 고쳐 쓰지 않는다.
 * 1차 시연 구간은 조제실이라, 병동 단계는 자리만 두고 흐리게 둔다.
 */
function stepper(trip) {
  if (RESET_PHASES.has(trip.phase)) {
    return el('div', { class: 'stepper stepper-unknown' }, [
      el('span', { class: 'step is-current step-reset', text: phaseText(trip) }),
    ]);
  }

  const cur = trackIndex(trip);

  // track 에 없는 단계가 오면(백엔드가 status_view.py 와 대조하며 바꿀 수 있다) 단독 칩으로.
  if (cur < 0) {
    return el('div', { class: 'stepper stepper-unknown' }, [
      el('span', { class: 'step is-current', text: phaseText(trip) }),
      el('span', { class: 'step-note', text: '알려진 단계 목록에 없음' }),
    ]);
  }

  return el('div', { class: 'stepper' }, PHASE_TRACK.map((p, i) => el('span', {
    class: [
      'step',
      i < cur ? 'is-done' : i === cur ? 'is-current' : 'is-future',
      p.zone === DEMO_ZONE ? 'zone-demo' : 'zone-later',
      p.bad ? 'step-bad' : '',
    ].filter(Boolean).join(' '),
    title: `${p.phase}${p.zone === DEMO_ZONE ? '' : ' · 1차 시연 범위 밖(병동)'}`,
    text: p.label,
  })));
}

function orderRow(o) {
  const st = orderState(o);
  const done = isPharmacySegmentDone(o);
  return el('div', { class: `order${isBadOrder(o) ? ' is-bad' : ''}${done ? ' is-done' : ''}` }, [
    el('span', { class: 'order-id', text: o.orderId || '—' }),
    o.patientId ? el('span', { class: 'order-cell', text: o.patientId }) : unknownCell('patient_id — REQUEST_ACCEPTED.detail 이 비면 얻을 수 없다'),
    o.itemId ? el('span', { class: 'order-cell', text: o.itemId }) : unknownCell('item_id — REQUEST_ACCEPTED.detail 이 비면 얻을 수 없다'),
    el('span', {
      class: `ostate ${st.cls}`,
      title: done ? `${st.name} · ${o.reason} — 조제실만 도는 구성에서는 정상 완주다` : st.name,
      text: st.ko,
    }),
    el('span', { class: 'order-reason', title: o.reason, text: o.reason || '' }),
    el('span', { class: 'order-stamp', text: simStamp(o.stamp) }),
  ]);
}

export function renderTrip(store, root, metaRoot) {
  const snap = store.snapshot;
  if (!snap) {
    replace(metaRoot, []);
    return replace(root, emptyNote('아직 받은 데이터가 없습니다'));
  }

  // 리셋이 멈춘 것(RESET_STUCK)은 저절로 안 풀린다. '리셋 중' 과 구분해서 보여준다.
  const stuck = store.alarms.some((a) => a.kind === 'RESET_STUCK');
  // 조제실만 도는 구성에서는 주문이 전부 HOLD_RETURN(pharmacy_only)으로 닫히는 것이 정상 완주다.
  // 하나라도 다른 결말이면 완주가 아니므로 표시하지 않는다.
  const lapDone = isPharmacyLapDone(snap.trip);
  replace(metaRoot, [
    stuck ? el('span', { class: 'flag flag-stuck', text: '리셋 멈춤 — 사람 개입 필요' })
      : snap.resetInProgress ? el('span', { class: 'flag flag-reset', text: '리셋 중' })
      : null,
    !stuck && snap.acceptingRequests === false
      ? el('span', { class: 'flag flag-stale', text: '요청 대기' }) : null,
    lapDone ? el('span', { class: 'flag flag-done', text: '조제실 한 바퀴 완료' }) : null,
  ].filter(Boolean));

  const t = snap.trip;
  if (!t) return replace(root, emptyNote('진행 중인 트립 없음'));

  const m = modeInfo(t.mode);
  const urgent = isUrgent(t.mode);

  const head = el('div', { class: 'trip-head' }, [
    el('span', { class: `mode-badge mode-big ${m.cls}`, title: m.label, text: m.short }),
    el('div', { class: 'trip-ids' }, [
      el('div', { class: 'trip-id', text: t.requestId || '—' }),
      el('div', { class: 'trip-sub' }, [
        t.destinationId
          ? el('span', { class: 'trip-dest', text: t.destinationId })
          : unknownCell('destination_id — REQUEST_ACCEPTED.detail 이 비면 얻을 수 없다'),
        t.robotId ? el('span', { class: 'trip-robot', text: t.robotId }) : null,
      ]),
    ]),
    // 현재 단계 — status_view.py 한글 원문 그대로.
    el('div', { class: 'phase-now' }, [
      el('span', { class: 'phase-now-label', text: '현재 단계' }),
      el('span', { class: 'phase-now-value', text: phaseText(t) }),
    ]),
    el('div', { class: 'trip-times' }, [
      el('div', { class: 'kv' }, [el('span', { text: '시작' }), el('b', { text: simClock(t.startedSimS) })]),
      el('div', { class: 'kv' }, [el('span', { text: '최근 이벤트' }), el('b', { text: simClock(t.lastEventSimS) })]),
    ]),
  ]);

  const sourceNote = el('div', { class: 'source-note' }, [
    m.unknown
      ? el('span', { class: 'note-warn', text: '모드·목적지·주문 상세를 외부 관찰로 얻지 못했습니다 (mode_source: null)' })
      : el('span', { text: `모드 출처: ${t.modeSource || UNKNOWN}` }),
    t.phaseSource ? el('span', { class: 'note-dim', text: `단계 출처: ${t.phaseSource}` }) : null,
  ]);

  const ordersBlock = t.orders.length
    ? el('div', { class: 'orders' }, [
        el('div', { class: 'order order-th' }, [
          el('span', { text: 'order_id' }), el('span', { text: 'patient_id' }), el('span', { text: 'item_id' }),
          el('span', { text: '상태' }), el('span', { text: '사유' }), el('span', { text: 'sim' }),
        ]),
        ...t.orders.map(orderRow),
      ])
    : emptyNote('주문 없음');

  replace(root, [
    el('article', { class: `trip${urgent ? ' is-urgent' : ''}${m.unknown ? ' is-mode-unknown' : ''}` }, [
      head, stepper(t), sourceNote,
    ]),
    ordersBlock,
  ]);
}
