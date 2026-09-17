// 알람: level 색, kind, 메시지. 최신이 위. URGENT_ARRIVING 은 눈에 띄게.
import { el, replace, emptyNote } from '../dom.js';
import { simStamp } from '../format.js';

const URGENT_KINDS = new Set(['URGENT_ARRIVING']);

// 저절로 안 풀리는 알람 — 사람이 손대야 한다. 화면에서 가장 세게 다룬다.
const CRITICAL_KINDS = new Set(['RESET_STUCK']);

function alarmRow(a) {
  const ref = [a.requestId, a.orderId].filter(Boolean).join(' · ');
  const critical = CRITICAL_KINDS.has(a.kind);
  return el('div', {
    class: `alarm alarm-${a.level}`
      + (URGENT_KINDS.has(a.kind) ? ' is-urgent' : '')
      + (critical ? ' is-critical' : ''),
  }, [
    el('span', { class: 'alarm-stamp', text: simStamp(a.stamp) }),
    el('div', { class: 'alarm-main' }, [
      el('div', { class: 'alarm-top' }, [
        el('span', { class: 'alarm-kind', text: a.kind || '—' }),
        ref ? el('span', { class: 'alarm-ref', text: ref }) : null,
      ]),
      el('div', { class: 'alarm-msg', text: a.message || '' }),
      critical ? el('div', { class: 'alarm-action', text: '저절로 풀리지 않습니다 — 사람이 개입해야 합니다' }) : null,
    ]),
  ]);
}

export function renderAlarms(store, root, metaRoot) {
  const list = store.alarms;
  if (!store.snapshot) {
    replace(metaRoot, []);
    return replace(root, emptyNote('데이터 없음'));
  }
  if (!list.length) {
    replace(metaRoot, [el('span', { style: 'color:var(--ok)', text: '이상 없음' })]);
    return replace(root, emptyNote('살아있는 알람 없음'));
  }

  // 표시 요건이 "최신이 위" 이므로 stamp 내림차순(동률은 원래 순서 유지).
  const shown = list
    .map((a, i) => ({ a, i }))
    .sort((x, y) => {
      // 사람이 손대야 하는 것은 접히면 안 되므로 맨 위로. 그 외에는 최신이 위.
      const cx = CRITICAL_KINDS.has(x.a.kind) ? 1 : 0;
      const cy = CRITICAL_KINDS.has(y.a.kind) ? 1 : 0;
      if (cx !== cy) return cy - cx;
      const sx = Number.isFinite(x.a.stamp) ? x.a.stamp : -Infinity;
      const sy = Number.isFinite(y.a.stamp) ? y.a.stamp : -Infinity;
      return sy - sx || x.i - y.i;
    })
    .map((p) => p.a);

  const counts = { error: 0, warn: 0, info: 0 };
  for (const a of shown) counts[a.level] += 1;

  replace(metaRoot, [
    counts.error ? el('span', { style: 'color:var(--error)', text: `error ${counts.error}` }) : null,
    counts.warn ? el('span', { style: 'color:var(--warn)', text: `warn ${counts.warn}` }) : null,
    counts.info ? el('span', { text: `info ${counts.info}` }) : null,
  ].filter(Boolean));

  replace(root, shown.map(alarmRow));

  // 벽 화면에는 아무도 스크롤하지 않는다. 화면 밖으로 밀린 알람이 있으면 그 사실을 남긴다.
  markOverflow(root);
}

/** 접힌 알람 수를 패널 바닥에 고정 표시한다. 없으면 표시도 없다. */
function markOverflow(root) {
  const rows = [...root.children].filter((n) => n.classList.contains('alarm'));
  if (!rows.length) return;

  const fold = root.scrollTop + root.clientHeight;
  const hidden = rows.filter((r) => r.offsetTop + r.offsetHeight > fold + 1).length;
  if (!hidden) return;

  // 마지막으로 접힌 것 중 가장 센 level 을 같이 알린다 — 잘린 게 error 면 알아야 한다.
  const worst = rows
    .filter((r) => r.offsetTop + r.offsetHeight > fold + 1)
    .some((r) => r.classList.contains('alarm-error')) ? 'error' : 'warn';

  root.appendChild(el('div', {
    class: `overflow-note overflow-${worst}`,
    text: `아래로 ${hidden}건 더${worst === 'error' ? ' (error 포함)' : ''}`,
  }));
}
