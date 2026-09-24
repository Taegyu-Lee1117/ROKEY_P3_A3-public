const fs = require('fs');
const path = require('path');
const pptxgen = require('pptxgenjs');
const D = require('./data.js');
const OUT = process.argv[2];

const C = { teal: '0F4C5C', teal2: '2A7F86', tint: 'EAF3F2', ink: '16252B', mute: '5B6B70', amber: 'B86E00', amberTint: 'FFF3DE', white: 'FFFFFF', line: 'D5E2E0' };
const STATUS = { '계약 합격': '2E7D32', 'L3 관측': '2A7F86', 'CI 통과': '3F6FB5', '코드 작성': '6B7478', '문서': '6D4C9A', '부분': 'B86E00' };
const F = 'Malgun Gothic';

const items = [];
D.sections.forEach(s => s.items.forEach(it => items.push({ ...it, sec: s })));

// ---------- markdown ----------
let md = `# 튜터 평가표 1:1 대응 — 발표 덱 원본\n\n`;
md += `> 작성 세션: 발표(LOQ)-P3A3/0923. 재범 요청(9/25): 튜터 평가 문서의 요구를 1:1 로 말하고 어떻게 대응했는지 보이는 발표.\n`;
md += `> 기준: ${D.asOf}. ${D.freeze}. 요구 원문은 [최종 발표 평가](../reference/tutor/final-presentation-evaluation.md) 2·3절 전사 그대로다(4–8절은 우리 작성 가이드라 요구로 세지 않는다).\n`;
md += `> 덱 파일: [tutor-response-deck.pptx](tutor-response-deck.pptx). 이 md 와 덱은 같은 데이터에서 만든다. 상태는 계약 합격 · L3 관측 · 문서 · 부분 중 하나다.\n\n`;
md += `| 평가 항목 | 요구 | 상태 | 남은 것 |\n| --- | --- | --- | --- |\n`;
items.forEach(it => { md += `| ${it.sec.id} ${it.sec.name}${it.sec.points ? ` · ${it.sec.points}점` : ''} | ${it.name} | ${it.status} | ${it.left} |\n`; });
items.forEach(it => {
  md += `\n## ${it.sec.id} ${it.name}\n\n> 튜터 요구: ${it.quote}\n\n**대응**: ${it.claim}\n\n`;
  it.did.forEach(d => { md += `- ${d}\n`; });
  md += `\n증거: ${it.evidence.join(' · ')}\n\n상태: **${it.status}**. 남은 것: ${it.left}\n`;
});
fs.writeFileSync(path.join(OUT, 'tutor-response.md'), md);

// ---------- pptx ----------
const p = new pptxgen();
p.layout = 'LAYOUT_WIDE'; // 13.33 x 7.5
p.title = '튜터 평가표 1:1 대응';

function txt(s, t, o) { s.addText(t, Object.assign({ isTextBox: true, fontFace: F, color: C.ink, margin: 0 }, o)); }
function footer(s, n) {
  txt(s, `${D.asOf} · ${D.freeze}`, { x: 0.5, y: 7.05, w: 10, h: 0.3, fontSize: 9, color: C.mute });
  txt(s, String(n), { x: 12.3, y: 7.05, w: 0.55, h: 0.3, fontSize: 9, color: C.mute, align: 'right' });
}
function chip(s, label, x, y) {
  const w = 0.25 + label.length * 0.17;
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 0.36, rectRadius: 0.08, fill: { color: STATUS[label] || C.mute }, line: { color: STATUS[label] || C.mute } });
  txt(s, label, { x, y, w, h: 0.36, fontSize: 12, bold: true, color: C.white, align: 'center', valign: 'middle' });
  return w;
}

// 1 표지
let n = 1;
let s = p.addSlide(); s.background = { color: C.teal };
txt(s, 'ROKEY P3 · A3 — 병원 약제 물류 디지털 트윈', { x: 0.8, y: 1.6, w: 11.7, h: 0.5, fontSize: 18, color: 'CFE7E5' });
txt(s, '튜터 평가표에 1:1 로 답한다', { x: 0.8, y: 2.3, w: 11.7, h: 1.1, fontSize: 44, bold: true, color: C.white });
txt(s, '요구 원문 → 우리가 한 일 → 증거(회차 · 파일) → 상태 → 남은 것', { x: 0.8, y: 3.6, w: 11.7, h: 0.5, fontSize: 20, color: C.white });
txt(s, `${D.asOf}\n${D.freeze}`, { x: 0.8, y: 5.6, w: 11.7, h: 0.8, fontSize: 13, color: 'CFE7E5' });

// 2 읽는 법 + 배점
n++; s = p.addSlide(); s.background = { color: C.white };
txt(s, '읽는 법', { x: 0.5, y: 0.4, w: 12, h: 0.7, fontSize: 32, bold: true });
txt(s, '튜터 평가표 7개 항목 · 110점. 요구 원문은 평가 문서 2 · 3절 전사 그대로다. 세부 요구 하나에 슬라이드 한 장.', { x: 0.5, y: 1.15, w: 12.3, h: 0.5, fontSize: 15, color: C.mute });
const rows = [[{ text: '평가 항목', options: { bold: true, color: C.white, fill: { color: C.teal } } }, { text: '배점', options: { bold: true, color: C.white, fill: { color: C.teal }, align: 'right' } }, { text: '세부 요구', options: { bold: true, color: C.white, fill: { color: C.teal } } }]];
D.sections.filter(x => x.points).forEach(x => rows.push([`${x.id} ${x.name}`, { text: `${x.points}`, options: { align: 'right' } }, x.items.map(i => i.name).join(' · ')]));
rows.push([{ text: '총점', options: { bold: true } }, { text: '110', options: { bold: true, align: 'right' } }, '']);
s.addTable(rows, { x: 0.5, y: 1.8, w: 7.6, colW: [3.1, 0.8, 3.7], fontFace: F, fontSize: 12, color: C.ink, border: { type: 'solid', pt: 0.5, color: C.line }, rowH: 0.38 });
txt(s, '상태 표시', { x: 8.6, y: 1.8, w: 4, h: 0.4, fontSize: 16, bold: true, color: C.teal });
const legend = [['계약 합격', '판정선(5/5 · DELIVERED · touch 0 · 녹화)을 넘은 회차가 있다'], ['L3 관측', 'Isaac 에서 돈 회차가 있다. 합격선은 아니다'], ['문서', '문서 · 설계로 답한다'], ['부분', '일부만 됐다. 남은 것을 적었다']];
legend.forEach((l, i) => { chip(s, l[0], 8.6, 2.35 + i * 0.75); txt(s, l[1], { x: 8.6, y: 2.75 + i * 0.75, w: 4.3, h: 0.3, fontSize: 11, color: C.mute }); });
txt(s, '회차 ID 는 GitHub #240 댓글 번호다. 동결 전 회차는 protocol evidence 가 아니라 관측이다.', { x: 0.5, y: 6.4, w: 12.3, h: 0.4, fontSize: 12, color: C.amber });
footer(s, n);

// 항목 슬라이드
let lastSec = null;
items.forEach(it => {
  if (it.sec !== lastSec && it.sec.points) {
    lastSec = it.sec;
    n++; s = p.addSlide(); s.background = { color: C.teal };
    txt(s, it.sec.id, { x: 0.8, y: 2.0, w: 3, h: 1.0, fontSize: 40, bold: true, color: 'CFE7E5' });
    txt(s, it.sec.name, { x: 0.8, y: 2.9, w: 11.5, h: 1.0, fontSize: 40, bold: true, color: C.white });
    txt(s, `${it.sec.points}점 · 세부 요구 ${it.sec.items.length}개: ${it.sec.items.map(i => i.name).join(' · ')}`, { x: 0.8, y: 4.1, w: 11.5, h: 0.5, fontSize: 18, color: C.white });
    footer(s, n);
  } else if (it.sec !== lastSec) { lastSec = it.sec; }
  n++; s = p.addSlide(); s.background = { color: C.white };
  txt(s, `${it.sec.id} ${it.sec.name}${it.sec.points ? ` · ${it.sec.points}점` : ''}`, { x: 0.5, y: 0.35, w: 9, h: 0.35, fontSize: 13, bold: true, color: C.teal2 });
  txt(s, it.name, { x: 0.5, y: 0.7, w: 9.5, h: 0.7, fontSize: 30, bold: true });
  chip(s, it.status, 11.0, 0.8);
  txt(s, it.claim, { x: 0.5, y: 1.45, w: 12.3, h: 0.55, fontSize: 16, color: C.mute });
  // 왼쪽: 요구 원문
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: 0.5, y: 2.15, w: 4.1, h: 3.3, rectRadius: 0.1, fill: { color: C.tint }, line: { color: C.tint } });
  txt(s, '튜터 요구(원문)', { x: 0.75, y: 2.35, w: 3.6, h: 0.35, fontSize: 13, bold: true, color: C.teal });
  txt(s, `“${it.quote}”`, { x: 0.75, y: 2.8, w: 3.6, h: 2.5, fontSize: 16, italic: true, valign: 'top' });
  // 오른쪽: 대응
  txt(s, '우리가 한 일', { x: 5.0, y: 2.15, w: 7.8, h: 0.35, fontSize: 13, bold: true, color: C.teal });
  s.addText(it.did.map((d, i) => ({ text: d, options: { bullet: true, breakLine: i < it.did.length - 1, paraSpaceAfter: 6 } })),
    { isTextBox: true, x: 5.0, y: 2.55, w: 7.8, h: 2.9, fontFace: F, fontSize: 14, color: C.ink, valign: 'top', margin: 0 });
  // 아래: 증거 + 남은 것
  txt(s, '증거', { x: 0.5, y: 5.65, w: 1.2, h: 0.3, fontSize: 12, bold: true, color: C.teal });
  txt(s, it.evidence.join('\n'), { x: 0.5, y: 5.95, w: 6.3, h: 1.0, fontSize: 10.5, color: C.mute, valign: 'top' });
  s.addShape(p.shapes.ROUNDED_RECTANGLE, { x: 7.0, y: 5.6, w: 5.8, h: 1.35, rectRadius: 0.1, fill: { color: C.amberTint }, line: { color: C.amberTint } });
  txt(s, '남은 것', { x: 7.2, y: 5.7, w: 5.4, h: 0.3, fontSize: 12, bold: true, color: C.amber });
  txt(s, it.left, { x: 7.2, y: 6.0, w: 5.4, h: 0.9, fontSize: 12, valign: 'top' });
  footer(s, n);
});

// 요약
n++; s = p.addSlide(); s.background = { color: C.white };
txt(s, '한눈에 — 요구별 상태', { x: 0.5, y: 0.35, w: 12, h: 0.6, fontSize: 28, bold: true });
const sr = [[{ text: '요구', options: { bold: true, color: C.white, fill: { color: C.teal } } }, { text: '상태', options: { bold: true, color: C.white, fill: { color: C.teal } } }, { text: '남은 것', options: { bold: true, color: C.white, fill: { color: C.teal } } }]];
items.forEach(it => sr.push([`${it.sec.id} ${it.name}`, { text: it.status, options: { bold: true, color: STATUS[it.status] } }, it.left]));
s.addTable(sr, { x: 0.5, y: 1.05, w: 12.3, colW: [3.0, 1.2, 8.1], fontFace: F, fontSize: 9, color: C.ink, border: { type: 'solid', pt: 0.5, color: C.line }, rowH: 0.27 });
footer(s, n);

p.writeFile({ fileName: path.join(OUT, 'tutor-response-deck.pptx') }).then(f => console.log('wrote', f, n, 'slides'));
