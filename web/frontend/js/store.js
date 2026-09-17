// store.js — 화면이 들고 있는 상태. seq 커서 / epoch 리셋 / server_run_id 교체를 여기서 처리한다.
//
// 규칙(API.md §0.2, §0.3, §3.1, §3.2)
//  - epoch 이 바뀌면 이벤트·알람을 통째로 버리고 새 snapshot 으로 다시 쌓는다.
//  - server_run_id 가 달라지면 커서를 버리고 처음부터.
//  - 이벤트는 서버가 준 순서(seq 오름차순) 그대로 둔다. 클라이언트에서 재정렬하지 않는다.

import { fetchEvents, fetchLogs } from './api.js';

/** DOM 이 무한정 커지지 않게. 넘치면 오래된 쪽을 버린다(현재 epoch 안에서). */
const MAX_EVENTS = 600;

export function createStore() {
  const s = {
    snapshot: null,      // normalizeSnapshot() 결과
    events: [],          // 현재 epoch 만, seq 오름차순
    alarms: [],          // 현재 epoch 만
    logs: [],
    cursor: 0,           // 마지막으로 본 seq
    serverRunId: null,
    epoch: null,
    backfilling: false,
    truncated: false,    // 오래된 이벤트를 버렸는가
    gap: false,          // seq 가 건너뛰어 못 받은 구간이 있는가
  };

  function hardReset(runId, epoch) {
    s.events = [];
    s.alarms = [];
    s.cursor = 0;
    s.truncated = false;
    s.gap = false;
    s.serverRunId = runId;
    s.epoch = epoch;
  }

  /** hello / snapshot 공통 처리. 바뀐 게 있으면 true. */
  function applySnapshot(vm) {
    const runChanged = vm.serverRunId && s.serverRunId && vm.serverRunId !== s.serverRunId;
    const epochChanged = s.epoch !== null && vm.epoch !== null && vm.epoch !== s.epoch;

    if (s.serverRunId === null || runChanged || epochChanged) {
      hardReset(vm.serverRunId || s.serverRunId, vm.epoch);
    }

    s.snapshot = vm;
    if (vm.epoch !== null) s.epoch = vm.epoch;

    // snapshot 의 alarms 는 "현재 살아있는 것" 전체이므로 그대로 진실로 삼는다.
    s.alarms = vm.alarms;

    // snapshot 의 recent_events 를 매번 합친다.
    // WS 의 events push 가 정본이지만, push 를 놓치거나 서버가 snapshot 만 보내는 동안에도
    // 타임라인이 멈추지 않게 한다. seq 중복은 applyEvents 가 걸러낸다.
    if (vm.recentEvents.length) applyEvents(vm.recentEvents);

    return { runChanged, epochChanged };
  }

  /** 이벤트 합치기. 이미 본 seq 는 버린다. WS push 와 snapshot 의 recent_events 가 함께 들어온다. */
  function applyEvents(list) {
    const fresh = list.filter((e) => {
      if (e.epoch !== null && s.epoch !== null && e.epoch !== s.epoch) return false; // 다른 세대는 섞지 않는다
      return e.seq === null || e.seq > s.cursor;
    });
    if (!fresh.length) return false;

    // seq 가 건너뛰었으면 그 사이를 못 받은 것이다. 백필이 메우기 전까지 화면에 밝힌다.
    const first = fresh.find((e) => e.seq !== null);
    if (s.cursor > 0 && first && first.seq > s.cursor + 1) s.gap = true;

    s.events = s.events.concat(fresh);
    s.cursor = maxSeq(fresh, s.cursor);
    trim();
    return true;
  }

  /** WS alarms push 는 델타가 아니라 **현재 살아있는 전체 목록**이다(API.md §3).
   *  통째로 갈아 끼운다 — 사라진 알람이 남지 않는다. */
  function applyAlarms(list) {
    s.alarms = list.filter((a) => a.epoch === null || s.epoch === null || a.epoch === s.epoch);
    return true;
  }

  function trim() {
    if (s.events.length <= MAX_EVENTS) return;
    s.events = s.events.slice(s.events.length - MAX_EVENTS);
    s.truncated = true;
  }

  /** 끊긴 구간 메우기 / 첫 연결 백필. has_more 를 따라가되 횟수를 제한한다. */
  async function backfillEvents() {
    if (s.backfilling || s.epoch === null) return false;
    s.backfilling = true;
    let changed = false;
    try {
      for (let page = 0; page < 10; page += 1) {
        const r = await fetchEvents({ epoch: s.epoch, since: s.cursor, limit: 500 });
        if (r.events.length && applyEvents(r.events)) changed = true;
        s.cursor = Math.max(s.cursor, r.nextSince || 0);
        if (!r.hasMore) break;
      }
      s.gap = false;
    } catch {
      // 백필 실패는 치명적이지 않다. 다음 WS push 부터 이어 받는다.
    } finally {
      s.backfilling = false;
    }
    return changed;
  }

  async function refreshLogs(level = 'warn') {
    try {
      s.logs = await fetchLogs({ level, limit: 200 });
      return true;
    } catch {
      return false;
    }
  }

  return { state: s, applySnapshot, applyEvents, applyAlarms, backfillEvents, refreshLogs };
}

function maxSeq(list, start) {
  return list.reduce((m, e) => (e.seq !== null && e.seq > m ? e.seq : m), start);
}
