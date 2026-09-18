// 조제기: 약별 슬롯, 재고, PAUSED, 보충 중. 벨트·보관함도 같이 본다.
// 1차 시연 구간(조제실)의 핵심 패널이라 보충 진행을 따로 드러낸다.
import { el, replace, emptyNote } from '../dom.js';
import { wallClock, refillSummary } from '../format.js';

// 보충 흐름 — 이벤트 '이름'만으로 판정한다(detail 은 표시 전용이라 쓰지 않는다).
const REFILL_FLOW = [
  { name: 'DISPENSER_PAUSED', label: '정지' },
  { name: 'REFILL_REQUESTED', label: '보충 요청' },
  { name: 'REFILL_DONE', label: '보충 완료' },
  { name: 'DISPENSER_RESUMED', label: '재개' },
];

function slotBox(s) {
  const empty = s.count <= 0;
  return el('div', { class: `slot${s.active ? ' is-active' : ''}${empty ? ' is-empty' : ''}` }, [
    el('div', { class: 'slot-top' }, [
      el('span', { class: 'slot-letter', text: s.slotName || (s.slot === null ? '?' : String(s.slot)) }),
      s.active ? el('span', { class: 'slot-active-tag', text: 'ACTIVE' }) : null,
    ]),
    // 용량이 계약에 없으므로 비율 막대를 그리지 않는다. 숫자 자체를 크게 보여준다.
    el('div', { class: 'slot-count', text: String(s.count) }),
    el('div', { class: 'slot-lot', title: s.expiry ? `유효기한 ${s.expiry}` : '', text: s.lotId || '—' }),
    empty ? el('div', { class: 'slot-empty-tag', text: '빈 슬롯' }) : null,
  ]);
}

/** 서버는 슬롯을 평평한 배열로 준다. 화면에서는 약(item_id)으로 묶는다. */
function groupByItem(slots) {
  const map = new Map();
  for (const s of slots) {
    if (!map.has(s.itemId)) map.set(s.itemId, []);
    map.get(s.itemId).push(s);
  }
  return [...map.entries()].map(([itemId, list]) => ({ itemId, slots: list }));
}

function itemBox(item, d) {
  const isPaused = d.pausedItemIds.includes(item.itemId);
  // refilling_item_ids 는 비어 있을 수 있다. 그때는 약품 미상 보충으로 패널 머리에서 알린다.
  const isRefilling = d.refillingItemIds.includes(item.itemId);
  const allEmpty = item.slots.every((s) => s.count <= 0);
  return el('div', { class: `disp-item${isPaused ? ' is-paused' : ''}` }, [
    el('div', { class: 'disp-head' }, [
      el('span', { class: 'disp-name', text: item.itemId || '—' }),
      el('span', { class: 'disp-flags' }, [
        isPaused ? el('span', { class: 'flag flag-paused', text: 'PAUSED' }) : null,
        isRefilling ? el('span', { class: 'flag flag-refill', text: '보충 중' }) : null,
        allEmpty && !isPaused ? el('span', { class: 'flag flag-empty', text: '재고 0' }) : null,
      ]),
    ]),
    el('div', { class: 'slots' }, item.slots.map(slotBox)),
  ]);
}

/** 보충이 어디까지 갔는지 — 이벤트 이름만 본다. */
function refillStrip(d, events) {
  if (!d.paused && !d.refilling) return null;

  let at = -1;
  for (const e of events) {
    const i = REFILL_FLOW.findIndex((f) => f.name === e.name);
    if (i >= 0) at = i;
  }

  return el('div', { class: 'strip strip-refill' }, [
    el('span', { class: 'strip-label', text: '보충' }),
    el('div', { class: 'refill-flow' }, REFILL_FLOW.map((f, i) => el('span', {
      class: `step ${i < at ? 'is-done' : i === at ? 'is-current' : 'is-future'}`,
      title: f.name,
      text: f.label,
    }))),
    el('span', { class: 'strip-spacer' }),
    d.refillingItemIds.length
      ? el('span', { class: 'strip-note', text: d.refillingItemIds.join(', ') })
      : el('span', { class: 'strip-note', text: '약품 미상' }),
  ]);
}

/** 마지막 보충이 무엇을 어디에 넣었는지 한 줄.
 *  v1 이거나 파싱이 깨졌으면(parsed=false) 이 줄을 그리지 않는다 — 지어낼 값이 없다. */
function lastRefillLine(d) {
  const r = d.lastRefill;
  if (!r || !r.parsed) return null;
  const sum = refillSummary(r);
  if (!sum || !sum.text) return null;
  return el('div', { class: 'strip strip-lastrefill', title: sum.tip }, [
    el('span', { class: 'strip-label', text: '마지막 보충' }),
    sum.color ? el('span', { class: 'kind-swatch', style: `background:${sum.color}` }) : null,
    el('span', { class: 'refill-text', text: sum.text }),
    el('span', { class: 'strip-spacer' }),
    el('span', { class: 'strip-age', text: Number.isFinite(r.stamp) ? r.stamp.toFixed(1) : '—' }),
  ]);
}

export function renderDispenser(store, root, metaRoot, fresh) {
  const snap = store.snapshot;
  if (!snap) {
    replace(metaRoot, []);
    return replace(root, emptyNote('데이터 없음'));
  }

  const d = snap.dispenser;
  const b = snap.belt;
  const c = snap.cabinet;

  // 서버가 준 stale 은 snapshot 을 만든 순간의 판정이다.
  // 갱신 자체가 멎었으면(fresh=false) 무엇이든 못 믿는다(요건 3).
  const dispStale = !fresh || !d || d.stale;
  const beltStale = !fresh || !b || b.stale;

  replace(metaRoot, d ? [
    el('span', { text: `대기열 ${d.queueLength}` }),
    d.paused ? el('span', { class: 'flag flag-paused', text: 'PAUSED' }) : null,
    d.refilling ? el('span', { class: 'flag flag-refill', text: '보충 중' }) : null,
    dispStale ? el('span', { class: 'flag flag-stale', text: 'STALE' }) : null,
  ].filter(Boolean) : [el('span', { class: 'flag flag-stale', text: '수신 없음' })]);

  const blocks = [];

  if (!d) {
    blocks.push(emptyNote('조제기 상태를 아직 못 받았습니다'));
  } else {
    const items = groupByItem(d.slots);
    if (!items.length) blocks.push(emptyNote('슬롯 정보 없음'));
    else blocks.push(...items.map((it) => itemBox(it, d)));

    const refill = refillStrip(d, store.events);
    if (refill) blocks.push(refill);
    const last = lastRefillLine(d);
    if (last) blocks.push(last);
  }

  blocks.push(el('div', { class: `strip${beltStale ? ' is-stale' : ''}` }, [
    el('span', { class: 'strip-label', text: '벨트' }),
    el('span', {
      class: `chip ${!fresh || !b ? 'chip-unknown' : b.occupied ? 'chip-on' : 'chip-off'}`,
      text: !fresh || !b ? 'unknown' : b.occupied ? 'OCCUPIED' : 'EMPTY',
    }),
    el('span', { class: `chip ${!fresh || !b ? 'chip-unknown' : b.atEnd ? 'chip-on' : 'chip-off'}`, text: 'AT_END' }),
    b && b.orderId ? el('span', { class: 'strip-note', text: b.orderId }) : null,
    el('span', { class: 'strip-spacer' }),
    el('span', { class: 'strip-age', text: b ? wallClock(b.wall) : '—' }),
  ]));

  blocks.push(el('div', { class: 'strip zone-later', title: '병동 구간 — 1차 시연 범위 밖' }, [
    el('span', { class: 'strip-label', text: '보관함' }),
    c
      ? el('span', { class: `chip ${!fresh ? 'chip-unknown' : c.present ? 'chip-on' : 'chip-off'}`, text: !fresh ? 'unknown' : c.present ? 'PRESENT' : 'EMPTY' })
      : el('span', { class: 'chip chip-unknown', text: '수신 없음' }),
    c && c.cabinetId ? el('span', { class: 'strip-note', text: c.cabinetId }) : null,
    c && c.orderId ? el('span', { class: 'strip-note', text: c.orderId }) : null,
    el('span', { class: 'strip-spacer' }),
    el('span', { class: 'strip-age', text: c ? wallClock(c.wall) : '—' }),
  ]));

  replace(root, blocks);
}
