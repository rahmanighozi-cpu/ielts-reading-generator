#!/usr/bin/env node
/* Headless behavioural test of a built exam page (needs: npm i jsdom).
 * Usage: NODE_PATH=<dir with node_modules> node smoke_test_html.js exam.html
 * Drives the real UI: start, answer via DOM events, flag, submit, score, review, timer expiry, resume. */
const { JSDOM, VirtualConsole } = require('jsdom'); const fs = require('fs');
let pass = 0, fail = 0; const ok = (c, m) => { c ? pass++ : (fail++, console.log('  FAIL:', m)); if (c) console.log('  ok  :', m); };
const html = fs.readFileSync(process.argv[2], 'utf8'); const errors = [];
function boot() { const vc = new VirtualConsole(); vc.on('jsdomError', e => errors.push(e.message)); vc.on('error', e => errors.push(String(e)));
  return new JSDOM(html, { runScripts: 'dangerously', pretendToBeVisual: true, url: 'https://exam.test/', virtualConsole: vc }); }
const sleep = ms => new Promise(r => setTimeout(r, ms));
function begin(d, mode, p) { const r = d.querySelector(p === undefined ? `#modes [data-m="${mode}"]` : `#modes [data-m="${mode}"][data-p="${p}"]`); r.checked = true; d.querySelector('#startbtn').click(); }
function api(dom) { const w = dom.window, d = w.document;
  const fill = (n, val) => { const g = w.__ielts.Q[n].g;
    if (g.type === 'mcq_multi') { d.querySelectorAll(`input[data-multi="${g.id}"]`).forEach(b => { if (val.includes(b.value) && !b.checked && !b.disabled) { b.checked = true; b.dispatchEvent(new w.Event('change', { bubbles: true })); } }); return; }
    const els = [...d.querySelectorAll(`[data-q="${n}"]`)]; const r = els.find(e => e.type === 'radio' && e.value === val);
    if (r) { r.checked = true; r.dispatchEvent(new w.Event('change', { bubbles: true })); return; }
    const e = els.find(e => e.tagName === 'SELECT' || e.type === 'text'); e.value = val; e.dispatchEvent(new w.Event(e.tagName === 'SELECT' ? 'change' : 'input', { bubbles: true })); };
  const keyOf = n => { const a = w.__ielts.Q[n].key.answer; return Array.isArray(a) ? a[0] : a; };
  return { w, d, fill, keyOf }; }

(async () => {
  let dom = boot(), { w, d, fill, keyOf } = api(dom);
  console.log('start screen'); ok(!!d.querySelector('#modes') && !!d.querySelector('#startbtn'), 'mode options and a Start button render'); ok(!d.querySelector('#timer'), 'no timer is running before Start is clicked'); ok(errors.length === 0, 'no script errors on load');
  console.log('band conversion'); const B = w.__ielts.bandFor;
  [[40,9],[39,9],[38,8.5],[37,8.5],[36,8],[35,8],[34,7.5],[33,7.5],[32,7],[30,7],[29,6.5],[27,6.5],[26,6],[23,6],[22,5.5],[19,5.5],[18,5],[15,5],[14,4.5],[13,4.5],[12,4],[10,4],[9,3.5],[8,3.5],[7,3],[6,3],[5,2.5],[4,2.5],[3,null],[0,null]]
    .forEach(([r, b]) => ok(B(r) === b, `raw ${r} -> ${b}`));
  console.log('full test flow'); begin(d, 'full');
  const NUMS = w.__ielts.NUMS; ok(NUMS.length === 40, '40 questions indexed'); ok(d.querySelectorAll('.nb').length === 40, '40 navigation buttons');
  ok(d.querySelector('#timer').textContent.trim() === '60 minutes remaining', 'header shows "60 minutes remaining" after Start');
  const done = new Set();
  for (const n of NUMS) { const g = w.__ielts.Q[n].g; if ([2, 10, 40].includes(n)) continue;
    if (g.type === 'mcq_multi') { if (done.has(g.id)) continue; done.add(g.id); fill(n, g.block.numbers.map(keyOf)); continue; }
    let v = keyOf(n);
    if (n === 6) v = '  FORECAST '; if (n === 26) v = 'Ten-Thousand'; if (n === 32) v = 'less   accurate';
    fill(n, v); }
  fill(2, 'TRUE'); // deliberately wrong (key FALSE)
  const answered = d.querySelectorAll('.nb.answered').length; ok(answered === 38, `38 answered after skipping Q10 and Q40 (got ${answered})`);
  ok(d.querySelector('#prog i').style.width === '95%' && /\d+ of 13/.test(d.querySelector('.part:not(.active) .pc').textContent), 'progress bar (95%) and per-part counts update');
  w.__ielts.state().cur = 5; d.querySelector('#flagbtn').click(); ok(d.querySelectorAll('.nb.flagged').length === 1, 'flag toggles on current question');
  const dis = [...d.querySelectorAll('input[data-multi]')]; ok(dis.filter(x => x.checked).length === 2 && dis.some(x => x.disabled), 'choose-TWO block caps selection at 2');
  d.querySelector('#fin').click(); ok(d.querySelector('#modal').classList.contains('on') && /2 questions are still unanswered/.test(d.querySelector('#modal').textContent), 'confirm dialog reports 2 unanswered');
  [...d.querySelectorAll('#modal button')].find(b => /Submit/.test(b.textContent)).click();
  console.log('results'); const t = id => d.querySelector(id).textContent;
  ok(t('#n-ok') === '37' && t('#n-bad') === '1' && t('#n-skip') === '2', `37 correct / 1 wrong / 2 blank (got ${t('#n-ok')}/${t('#n-bad')}/${t('#n-skip')})`);
  ok(/37\s*\/\s*40/.test(t('#rawscore')), 'raw score 37 / 40'); ok(/8\.5/.test(d.querySelector('.bandbox').textContent) && d.querySelector('#bandnum').textContent === '8.5', 'band is the headline result: 8.5');
  ok(/needs about 35\/40|at or above/.test(d.querySelector('#results').textContent), 'band 8 gap message present');
  console.log('review'); d.querySelector('#rv').click();
  ok(d.querySelectorAll('.fbrow').length === 40, '40 feedback rows'); ok(d.querySelectorAll('.fbrow.bad').length === 1 && d.querySelectorAll('.fbrow.skip').length === 2, 'statuses: 1 bad, 2 skipped');
  ok([...d.querySelectorAll('input,select')].every(x => x.disabled), 'inputs locked in review');
  d.querySelector('[data-showev="1"]').click(); const mk = d.querySelector('.para mark.ev'); ok(!!mk && /twelfth century/.test(mk.textContent), 'evidence highlighted in passage for Q1');
  d.querySelector('[data-showev="31"]').click(); ok(/larger than in a control group/.test(d.querySelector('.part-view:not([hidden]) .para mark.ev').textContent), 'evidence found in unlabelled passage (Q31)');
  console.log('timer expiry'); d.querySelector('#tores').click(); d.querySelector('#rt').click(); [...d.querySelectorAll('#modal button')].find(b => /Clear/.test(b.textContent)).click();
  begin(d, 'part', 0); ok(/^20 minutes remaining$/.test(d.querySelector('#timer').textContent.trim()), 'single-part timer shows 20 minutes remaining');
  console.log('highlight + note + notepad'); { const p0 = d.querySelector('.part-view:not([hidden]) .para p'); const rg = d.createRange(); rg.setStart(p0.firstChild, 0); rg.setEnd(p0.firstChild, 12); const sl = w.getSelection(); sl.removeAllRanges(); sl.addRange(rg);
    p0.dispatchEvent(new w.MouseEvent('mouseup', { bubbles: true })); ok(!d.querySelector('#seltool').hidden, 'selecting text opens the highlight toolbar');
    d.querySelector('#seltool [data-act="hl"]').click(); ok(!!d.querySelector('.passage mark.u-hl'), 'Highlight wraps the selection');
    const mk = d.querySelector('.passage mark.u-hl'); mk.dispatchEvent(new w.MouseEvent('mouseup', { bubbles: true })); d.querySelector('#seltool [data-act="unhl"]').click(); ok(!d.querySelector('.passage mark.u-hl'), 'Remove highlight unwraps it');
    const p1 = d.querySelector('.part-view:not([hidden]) .para p'); const r2 = d.createRange(); r2.setStart(p1.firstChild, 0); r2.setEnd(p1.firstChild, 8); sl.removeAllRanges(); sl.addRange(r2); p1.dispatchEvent(new w.MouseEvent('mouseup', { bubbles: true }));
    d.querySelector('#seltool [data-act="note"]').click(); d.querySelector('#seltool input').value = 'check this'; d.querySelector('#seltool [data-act="save"]').click(); ok(d.querySelector('.passage mark.u-note').dataset.note === 'check this', 'Note attaches text to a highlight');
    d.querySelector('#notebtn').click(); ok(!d.querySelector('#notepad').hidden, 'Notepad opens'); const ta = d.querySelector('#notes'); ta.value = 'scratch'; ta.dispatchEvent(new w.Event('input', { bubbles: true })); ok(w.__ielts.state().notes === 'scratch', 'Notepad text is kept in state'); d.querySelector('#notebtn').click(); }
  fill(1, 'TRUE'); w.__ielts.state().deadline = Date.now() + 900; await sleep(2000);
  ok(/Time is up/.test(d.querySelector('#results h1').textContent), 'auto-submits when the countdown reaches zero'); ok(!d.querySelector('.bandbox') && !!d.querySelector('.bandhero.ind') && /^(\d\.\d|below 2\.5)$/.test(d.querySelector('#bandnum').textContent), 'single part shows an INDICATIVE band, not a full-test band'); ok(d.querySelector('#modal').classList.contains('on') && /Time is up/.test(d.querySelector('#modal').textContent), 'time-up notice is shown');
  ok(/1\s*\/\s*13/.test(t('#rawscore')), 'single-part score out of 13');
  console.log('resume'); d.querySelector('#rt').click(); [...d.querySelectorAll('#modal button')].find(b => /Clear/.test(b.textContent)).click();
  d.querySelector('#modal [class~="primary"]').click(); begin(d, 'untimed'); ok(d.querySelector('#timer').textContent.trim() === 'Untimed', 'untimed mode shows Untimed');
  fill(3, 'NOT GIVEN'); fill(7, 'Moon'); w.__ielts.showStart(); const rs = d.querySelector('#resume'); ok(!!rs, 'resume banner offered');
  rs.click(); ok(d.querySelector('[data-q="3"][value="NOT GIVEN"]').checked && d.querySelector('input[data-q="7"]').value === 'Moon', 'answers restored after resume');
  ok(errors.length === 0, 'no script errors during whole run' + (errors.length ? ': ' + errors.slice(0, 3).join(' | ') : ''));
  console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
