// main.js — 배선. 연결 -> store -> 패널. 판정 로직은 여기 두지 않는다.
import { connect, fetchSnapshot, fetchOrderPool, fetchDestinations, isFixtureMode, postReset, postRequest, PUSH_GRACE_S } from './api.js';
import { createStore } from './store.js';
import { renderHeader } from './panels/header.js';
import { renderTrip } from './panels/trip.js';
import { renderDispenser } from './panels/dispenser.js';
import { renderSignals } from './panels/signals.js';
import { renderAlarms } from './panels/alarms.js';
import { renderTimeline } from './panels/timeline.js';
import { renderLogs, renderLogFilters } from './panels/logs.js';
import { el, replace, emptyNote } from './dom.js';
import { acceptWaitSuffix } from './format.js';

const $ = (id) => document.getElementById(id);

/** 시연 모드는 **URL 파라미터로만** 켠다(`?demo=1`). 폭으로 자동 전환하지 않는다 —
 *  이 모드는 신호·타임라인·로그를 **감춘다.** 정보를 감추는 전환이 창 크기 때문에
 *  저절로 일어나면 안 된다. 좁은 창은 이미 두 칸 배치가 따로 받고 있다.
 *  발표 배치: 1920 한 화면의 왼쪽은 Isaac, 오른쪽 약 960 이 이 화면이다(재범 결정 9/18). */
if (new URLSearchParams(location.search).get('demo') === '1') document.body.classList.add('is-demo');

const store = createStore();
let conn = { state: 'connecting', detail: '', attempt: 0, source: isFixtureMode ? 'fixture' : '' };
let activeTab = 'timeline';
let lastMessageAt = 0;   // 어떤 WS 메시지든 마지막으로 받은 시각(performance.now)
let commandsHidden = false; // 서버가 403 을 주면 다시 안 보여준다

// ---------------------------------------------------------------- 그리기

/** 신선도는 데이터가 안 와도 늙어야 하므로, 렌더는 주기적으로도 돈다. */
function render() {
  const live = conn.state === 'open';
  const s = store.state;

  // 서버는 변화가 없어도 1초에 한 번 push 한다. 그래서 소켓의 침묵은 곧 죽음이다.
  // 값의 나이(age_wall_s)는 서버가 준 것을 그대로 쓰고, 여기서는 '갱신이 끊겼는가'만 본다.
  const sinceMsg = lastMessageAt ? (performance.now() - lastMessageAt) / 1000 : Infinity;
  const fresh = live && sinceMsg <= PUSH_GRACE_S;

  renderHeader(s, conn, fresh, sinceMsg);
  renderTrip(s, $('trip'), $('trip-meta'), fresh);
  renderDispenser(s, $('dispenser'), $('dispenser-meta'), fresh);
  renderSignals(s, $('signals'), $('signals-meta'), fresh, sinceMsg);
  // 시연 모드에서 알람 패널은 알람이 있을 때만 자리를 쓴다.
  // **그리기 전에** 바꾼다 — renderAlarms 안의 접힘 계산이 clientHeight 를 읽으므로,
  // 패널이 아직 display:none 이면 전부 접힌 것으로 세고 "아래로 N건 더" 가 붙는다.
  document.body.classList.toggle('has-alarm', !!(s.alarms && s.alarms.length));
  renderAlarms(s, $('alarms'), $('alarms-meta'));

  if (activeTab === 'timeline') renderTimeline(s, $('timeline'));
  else renderLogs(s, $('logs'));

  // 대화상자가 떠 있는 동안 트립·리셋 상태가 바뀌면 보내기 가능 여부도 따라간다.
  if ($('request-dialog').open) updateSubmitState();

  updateCommands(s);
}

// ---------------------------------------------------------------- 명령 (§7)

function updateCommands(s) {
  const box = $('commands');
  const enabled = !commandsHidden && !!s.snapshot && s.snapshot.commandsEnabled;
  box.hidden = !enabled;
}

/** 403 이면 명령 UI 를 감춘다(요건 4). */
function handleCommandResult(r, label) {
  if (r.forbidden) {
    commandsHidden = true;
    $('commands').hidden = true;
    note(`${label}: 서버가 명령을 받지 않습니다 (403 ${r.code || 'commands_disabled'})`);
    return;
  }
  if (!r.ok) {
    note(`${label} 실패: ${r.code || r.status}${r.message ? ` — ${r.message}` : ''}`);
    return;
  }
  if (label === '리셋') {
    // 202 Accepted — 동기 응답에 epoch 이 없다. 새 epoch 은 WS snapshot 으로 온다(§7.1).
    note('리셋 요청됨 — 새 epoch 은 서버가 보내는 대로 반영됩니다');
    return;
  }
  note(`${label} 보냄`);
}

function note(text) {
  const n = $('toast');
  n.textContent = text;
  n.hidden = false;
  clearTimeout(note._t);
  note._t = setTimeout(() => { n.hidden = true; }, 4000);
}

// ---- 요청 넣기 (§7.2 + §7.3) -----------------------------------------
//
// order_id 는 주문 풀에 있고 미사용이어야 수락된다. 자유 입력은 거의 거부되므로
// 풀에서 고르게 한다. 여러 건을 고르면 묶음 요청이 된다 — 웹이 묶음을 만드는 첫 경로다.

let pool = null;             // {source, problems[], orders[]} · null 이면 아직 못 받았다
let destinations = null;     // {source, destinations[]} — 후보 목록일 뿐 검증용이 아니다
const selected = new Set();  // 고른 order_id
let destTouched = false;     // 사람이 목적지를 직접 고쳤는가

/** request_id 는 새 것이어야 한다(리셋을 지나면 다시 쓸 수 있게 되지만 기다릴 이유가 없다).
 *  접두가 `web-` 이라 발행기의 `r<epoch>-<seq>` 와 겹치지 않고,
 *  epoch 과 시각이 붙어 있어 페이지를 새로 열어도 안 겹친다. */
function suggestRequestId() {
  const d = new Date();
  const p = (n) => String(n).padStart(2, '0');
  const epoch = store.state.snapshot && store.state.snapshot.epoch !== null
    ? store.state.snapshot.epoch : 0;
  return `web-${epoch}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

// 거부 사유는 error.code 로만 갈래를 친다. message 문구는 바뀔 수 있어 표시 전용이다(§0.4).
// 기다렸다 다시 누르면 되는 것들 — 사람이 입력을 고칠 게 없다.
const TRANSIENT_CODES = new Set(['trip_in_progress', 'barrier_running', 'refill_in_progress']);

const REJECT_HINT = {
  // 기다리면 풀리지만 얼마나 걸릴지 모른다(보충 28-34 sim s, 실패할 수도 있다).
  refill_in_progress: '보충이 끝나면 다시 눌러 주세요. 조제기 패널에서 진행을 볼 수 있습니다.',
  bad_mode_for_orders: '모드를 묶음으로 바꾸거나 주문을 하나만 고르세요.',
  trip_in_progress: '진행 중인 트립이 끝나면 다시 눌러 주세요. 고를 것은 그대로 두었습니다.',
  barrier_running: '리셋이 도는 중입니다. 끝나면 다시 눌러 주세요.',
  duplicate_request_id: '새 request_id 를 넣어 두었습니다. 그대로 다시 누르시면 됩니다.',
  empty_orders: '주문을 하나 이상 고르세요.',
  bad_destination: 'destination_id 모양이 맞지 않습니다.',
  unknown_or_used_order: '풀에 없거나 이미 쓴 주문입니다. 목록을 다시 받았습니다.',
};

/** 409 처리. 코드별로 사람이 다음에 할 일을 정해 준다. */
async function handleRequestRejection(r) {
  const code = r.code || 'rejected';

  // 실물에서는 goal 거부에 사유가 안 실려 온다. 미리 못 잡은 것은 사유 불명으로 온다(§0.4).
  //
  // 사유가 비었을 때 화면이 원인을 지어내지 않는다. 오케스트레이터 로그에 흔한 원인이
  // 셋 있지만, 그중 무엇인지 화면은 모른다. 틀린 사유를 확신 있게 보여주면
  // 사람이 엉뚱한 곳을 본다. "흔한 원인" 이라고 밝히고 어디를 볼지만 준다.
  if (code === 'rejected' && !r.message) {
    showRequestError(
      '거부됨 (사유 없음) — orchestrator 가 사유를 싣지 않았습니다. '
      + '흔한 원인: 진행 중 트립, 목적지 정거장 생성 실패. '
      + '에러 로그 탭에서 orchestrator 줄을 확인하세요.'
    );
  } else {
    const head = code === 'rejected' ? '거부됐습니다 (사유 불명)' : `거부됨 — ${code}`;
    showRequestError([head, r.message, REJECT_HINT[code] || ''].filter(Boolean).join(' · '));
  }

  if (code === 'duplicate_request_id') $('f-request-id').value = suggestRequestId();
  if (code === 'bad_destination') $('f-destination').focus();

  // 남이 그 주문을 먼저 썼을 수 있다. 목록을 다시 받아 고른 것을 정리한다.
  if (code === 'unknown_or_used_order') {
    try {
      pool = await fetchOrderPool();
      for (const o of pool.orders) if (o.used) selected.delete(o.orderId);
      renderPool();
      updateSubmitState();
    } catch { /* 못 받으면 그대로 둔다 */ }
  }

  return TRANSIENT_CODES.has(code);
}

function modeOptions(count) {
  // 1건이면 1인/긴급, 여러 건이면 묶음(병실/병동).
  return count > 1
    ? [{ v: 2, t: '2 · 병실 묶음 (BATCH_ROOM)' }, { v: 3, t: '3 · 병동 묶음 (BATCH_WARD)' }]
    : [{ v: 0, t: '0 · 1인 (SINGLE)' }, { v: 1, t: '1 · 긴급 (URGENT)' }];
}

function renderModeSelect() {
  const sel = $('f-mode');
  const want = modeOptions(selected.size);
  const keep = sel.value;
  replace(sel, want.map((o) => el('option', { value: String(o.v), text: o.t })));
  if (want.some((o) => String(o.v) === keep)) sel.value = keep;
}

function renderPool() {
  const root = $('pool');
  $('pool-source').textContent = pool ? `source: ${pool.source}` : '';

  // 풀 파일이 잘못됐으면 이유를 숨기지 않는다.
  const probs = $('pool-problems');
  if (pool && pool.problems.length) {
    probs.hidden = false;
    probs.textContent = `주문 풀 문제: ${pool.problems.join(' / ')}`;
  } else {
    probs.hidden = true;
  }

  if (!pool) return replace(root, emptyNote('주문 풀을 불러오는 중…'));
  if (!pool.orders.length) {
    return replace(root, emptyNote('주문 풀이 비어 있습니다 (서버가 풀을 모릅니다)'));
  }

  replace(root, pool.orders.map((o) => {
    const id = `pool-${o.orderId}`;
    const box = el('input', {
      type: 'checkbox', id, value: o.orderId,
      disabled: o.used,
      onchange: (ev) => {
        if (ev.currentTarget.checked) selected.add(o.orderId); else selected.delete(o.orderId);
        renderModeSelect();
        autofillDestination();
        updateSubmitState();
      },
    });
    box.checked = selected.has(o.orderId);
    // label 이 input 을 감싸고 있으므로 for 를 걸지 않는다.
    // 둘 다 있으면 체크박스를 직접 눌렀을 때 label 이 한 번 더 넘겨 토글이 상쇄된다.
    return el('label', { class: `pool-row${o.used ? ' is-used' : ''}` }, [
      box,
      el('span', { class: 'pool-id', text: o.orderId }),
      el('span', { class: 'pool-cell', text: o.patientId || '—' }),
      el('span', { class: 'pool-cell', text: o.itemId || '—' }),
      el('span', { class: 'pool-cell', text: o.bed || '—' }),
      o.used ? el('span', { class: 'flag flag-stale', text: '사용됨' }) : null,
    ]);
  }));
}

/** 고른 주문의 침상을 목적지에 채워 둔다. 사람이 직접 고친 뒤에는 건드리지 않는다.
 *  1인·긴급은 어차피 서버가 풀의 침상으로 덮어쓰지만, 묶음은 이 값이 그대로 쓰인다. */
function autofillDestination() {
  if (destTouched) return;
  const field = $('f-destination');
  if (!selected.size) { field.value = ''; return; }

  const byId = new Map((pool ? pool.orders : []).map((o) => [o.orderId, o]));
  const beds = [...selected].map((id) => (byId.get(id) || {}).bed).filter(Boolean);
  // 고른 것들의 침상이 하나로 모이면 그걸 쓴다. 갈리면 사람이 정해야 한다(묶음 목적지).
  const uniq = [...new Set(beds)];
  field.value = uniq.length === 1 ? uniq[0] : '';
}

/** 고른 주문 중 "지금 넣으면 서버가 거부할" 것을 찾는다.
 *
 *  **판정은 서버가 한다**(409 `refill_in_progress`). 이 함수는 누르기 전에 미리
 *  알리기 위한 **표시용**이고 판정이 아니다. 그래서 서버와 **같은 규칙**을 쓴다
 *  (api.md §0.4) — 어긋나면 화면이 "거부됩니다" 라고 해놓고 서버는 받거나 그 반대가 된다.
 *
 *    - `paused_item_ids` 에 있거나
 *    - 그 약품 슬롯이 **전부** count == 0 이거나 active == false
 *    - **슬롯에 아예 없으면 판단하지 않는다** (모르는 것으로 거부하지 않는다)
 *
 *  버튼은 잠그지 않는다. 보충은 28-34 sim s 이고 실패할 수 있어서, 잠그면 실패했을 때
 *  영영 안 풀리고 사람이 눌러 볼 수단조차 없어진다.
 */
function refillBlockedOrders() {
  const snap = store.state.snapshot;
  const d = snap && snap.dispenser;
  if (!d || !pool || !selected.size) return [];

  const byId = new Map(pool.orders.map((o) => [o.orderId, o]));
  const slotsOf = new Map();
  for (const sl of d.slots) {
    if (!slotsOf.has(sl.itemId)) slotsOf.set(sl.itemId, []);
    slotsOf.get(sl.itemId).push(sl);
  }

  const out = [];
  for (const id of selected) {
    const o = byId.get(id);
    if (!o || !o.itemId) continue;
    const slots = slotsOf.get(o.itemId);
    if (!slots) continue;                                  // 슬롯에 없는 약 — 판단하지 않는다
    const paused = d.pausedItemIds.includes(o.itemId);
    const allDown = slots.every((sl) => sl.count === 0 || !sl.active);
    if (paused || allDown) out.push({ orderId: id, itemId: o.itemId });
  }
  return out;
}

function updateSubmitState() {
  const n = selected.size;
  const mode = Number($('f-mode').value);
  const snap = store.state.snapshot;

  // 눌러 봐야 409 인 상황은 미리 막고 이유를 적는다.
  // 기준은 reset_in_progress 가 아니라 **accepting_requests** 다 —
  // RESET_DONE 뒤에도 orchestrator 가 settle(약 3.5초)까지 더 거부하기 때문이다.
  const blocked = snap && !snap.acceptingRequests
    ? (snap.resetInProgress ? '리셋이 도는 중입니다' : `리셋 뒤 대기 중입니다${acceptWaitSuffix(snap)}`)
    : snap && snap.trip ? `진행 중 트립(${snap.trip.requestId})이 끝나야 넣을 수 있습니다`
    : null;

  const busy = refillBlockedOrders();
  const busyNote = busy.length
    ? `보충 중 — 요청은 거부됩니다 (${busy.map((b) => `${b.orderId} ${b.itemId}`).join(', ')})`
    : null;

  // 보충 중은 버튼을 잠그지 않는다. 알리기만 하고 누를지는 사람이 정한다.
  $('request-submit').disabled = n === 0 || !!blocked;
  const note = $('request-note');
  note.textContent = blocked
    || busyNote
    || (n === 0 ? '주문을 하나 이상 고르세요'
      : n === 1 ? '1건 — 단건 요청' : `${n}건 — 묶음 요청`);
  note.className = busyNote && !blocked ? 'dialog-note is-warn' : 'dialog-note';
  updateDestinationHint(mode, n);
}

/** 목적지 칸 아래 안내.
 *  - 1인(0)·긴급(1) 은 서버가 풀의 환자→침상 매핑으로 덮어쓴다. 보낸 값과 다를 수 있다.
 *  - 후보 목록(GET /api/destinations)에 없는 값도 **수락된다**. 검증이 아니라 경고만 한다. */
function updateDestinationHint(mode, count) {
  const hint = $('dest-hint');
  const value = $('f-destination').value.trim();
  const overridden = count > 0 && (mode === 0 || mode === 1);

  const known = destinations
    ? destinations.destinations.some((d) => d.destinationId === value)
    : true; // 목록을 못 받았으면 경고하지 않는다

  const parts = [];
  if (!value && count > 1) parts.push('고른 주문들의 침상이 갈립니다 — 묶음 목적지를 직접 정하세요');
  if (overridden) parts.push('1인·긴급은 서버가 주문 풀의 침상으로 덮어씁니다');
  if (value && !known) parts.push(`후보 목록에 없는 목적지입니다 — 수락은 되지만 실물에서 GoToZone 이 거부해 HOLD_RETURN 으로 끝날 수 있습니다`);

  hint.hidden = !parts.length;
  hint.className = 'dialog-hint' + ((value && !known) || (!value && count > 1) ? ' is-warn' : '');
  hint.textContent = parts.join(' · ');
}

function showRequestError(text) {
  const box = $('request-error');
  box.textContent = text || '';
  box.hidden = !text;
}

async function openRequestDialog() {
  selected.clear();
  destTouched = false;
  $('f-destination').value = '';
  showRequestError('');
  $('f-request-id').value = suggestRequestId();
  renderModeSelect();
  updateSubmitState();
  renderPool();
  $('request-dialog').showModal();

  const [poolRes, destRes] = await Promise.allSettled([fetchOrderPool(), fetchDestinations()]);

  pool = poolRes.status === 'fulfilled'
    ? poolRes.value
    // §7.3 이 아직 없는 서버면 404 다. 풀 없이도 대화상자는 뜬다.
    : { source: poolRes.reason && poolRes.reason.status === 404 ? 'none (서버에 /api/order_pool 없음)' : `오류 ${poolRes.reason}`, problems: [], orders: [] };

  destinations = destRes.status === 'fulfilled' ? destRes.value : null;
  if (destinations) {
    replace($('dest-list'), destinations.destinations.map((d) =>
      el('option', { value: d.destinationId, label: d.kind })));
  }

  renderPool();
  updateSubmitState();
}

function wireCommands() {
  $('btn-reset').addEventListener('click', async () => {
    if (!confirm('시뮬을 리셋합니다. 진행 중 트립은 중단됩니다. 계속할까요?')) return;
    try {
      handleCommandResult(await postReset(), '리셋');
    } catch (err) {
      note(`리셋 실패: ${err.message}`);
    }
  });

  $('btn-request').addEventListener('click', openRequestDialog);
  $('request-cancel').addEventListener('click', () => $('request-dialog').close());
  $('f-destination').addEventListener('input', () => { destTouched = true; updateSubmitState(); });
  $('f-mode').addEventListener('change', updateSubmitState);

  $('request-form').addEventListener('submit', async (ev) => {
    ev.preventDefault();
    showRequestError('');

    const byId = new Map((pool ? pool.orders : []).map((o) => [o.orderId, o]));
    const orders = [...selected].map((id) => {
      const o = byId.get(id);
      return { order_id: id, patient_id: o ? o.patientId : null, item_id: o ? o.itemId : null };
    });
    const req = {
      request_id: $('f-request-id').value.trim(),
      mode: Number($('f-mode').value),
      destination_id: $('f-destination').value.trim(),
      orders,
    };
    const missing = [
      !orders.length ? '주문(1건 이상)' : null,
      !req.destination_id ? 'destination_id' : null,
      !req.request_id ? 'request_id' : null,
    ].filter(Boolean);
    if (missing.length) {
      showRequestError(`${missing.join(' · ')} 을(를) 채워야 합니다`);
      return;
    }
    const what = orders.length > 1 ? `묶음 ${orders.length}건` : '1건';
    if (!confirm(`요청 ${req.request_id} (${what}) 를 ${req.destination_id} 로 보냅니다. 계속할까요?`)) return;

    let r;
    try {
      r = await postRequest(req);
    } catch (err) {
      showRequestError(`보내기 실패: ${err.message}`);
      return;
    }

    if (r.ok) {
      $('request-dialog').close();
      // 서버가 목적지를 덮어썼으면 그 사실을 알린다 — 보낸 값과 다를 수 있다.
      const changed = r.appliedDestinationId && r.appliedDestinationId !== req.destination_id;
      note(changed
        ? `요청 ${req.request_id} 보냄 (${what}) — 목적지는 ${r.appliedDestinationId} 로 적용됨 (${r.destinationSource || '출처 미상'})`
        : `요청 ${req.request_id} 보냄 (${what})`);
      return;
    }
    if (r.forbidden) {
      $('request-dialog').close();
      handleCommandResult(r, '요청');
      return;
    }
    await handleRequestRejection(r);
  });
}

// ---------------------------------------------------------------- 탭

function wireTabs() {
  for (const tab of document.querySelectorAll('.tab')) {
    tab.addEventListener('click', () => {
      activeTab = tab.dataset.tab;
      for (const t of document.querySelectorAll('.tab')) t.classList.toggle('is-active', t === tab);
      $('timeline').hidden = activeTab !== 'timeline';
      $('logs').hidden = activeTab !== 'logs';
      $('timeline-filters').hidden = activeTab !== 'timeline';
      $('log-filters').hidden = activeTab !== 'logs';
      render();
    });
  }
  renderLogFilters($('log-filters'), render);
  $('log-filters').hidden = true;
}

// ---------------------------------------------------------------- 연결

/** hello 또는 재연결 뒤: 빈 구간을 seq 로 메우고 로그를 다시 받는다(§3.1). */
async function afterConnected() {
  await store.backfillEvents();
  await store.refreshLogs('warn');
  render();
}

function start() {
  wireTabs();
  wireCommands();
  render();

  // 첫 화면은 GET /api/snapshot 하나면 된다(§1). WS 가 늦거나 죽어 있어도 상태는 보여 주되,
  // 연결이 끊긴 것은 배너·흐림·신호 unknown 으로 분명히 드러낸다(요건 3).
  if (!isFixtureMode) {
    fetchSnapshot()
      .then((vm) => { store.applySnapshot(vm); render(); })
      .catch(() => { /* 서버가 아직 없으면 WS 쪽에서 재시도한다 */ });
  }

  connect({
    onStatus: (st) => {
      const wasDown = conn.state !== 'open';
      conn = { ...conn, ...st };
      render();
      if (st.state === 'open' && wasDown && !isFixtureMode) {
        // 끊겼다 붙었으면 snapshot 을 한 번 더 받아 현재 상태를 맞춘다.
        fetchSnapshot().then((vm) => { store.applySnapshot(vm); return afterConnected(); }).catch(() => {});
      }
    },

    onHello: (vm) => {
      lastMessageAt = performance.now();
      store.applySnapshot(vm);
      render();
      if (!isFixtureMode) afterConnected();
    },

    onSnapshot: (vm) => {
      lastMessageAt = performance.now();
      const { runChanged, epochChanged } = store.applySnapshot(vm);
      render();
      // 세대가 바뀌었으면 새 epoch 의 이벤트를 처음부터 다시 받는다(§3.2).
      if (runChanged || epochChanged) afterConnected();
    },

    onEvents: (list) => { lastMessageAt = performance.now(); if (store.applyEvents(list)) render(); },
    onAlarms: (list) => { lastMessageAt = performance.now(); if (store.applyAlarms(list)) render(); },

    // fixture 모드에서만 쓰인다. 실제 서버에서는 GET /api/logs 로 받는다.
    onLogs: (list) => { store.state.logs = list; render(); },
  });

  // 데이터가 안 와도 신선도는 늙어야 한다.
  setInterval(render, 250);

  // 로그는 push 가 없으므로 주기적으로 다시 받는다.
  if (!isFixtureMode) setInterval(() => { store.refreshLogs('warn').then((ok) => { if (ok) render(); }); }, 5000);
}

start();
