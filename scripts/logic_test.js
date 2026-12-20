#!/usr/bin/env node
/* Zero-dependency logic test for a built exam page. Needs only Node (no npm, no network, no jsdom).
 * Usage: node logic_test.js exam.html
 * Runs the page's real script in a sandbox with a permissive stub DOM, then checks scoring, normalisation,
 * choose-N partial credit, band conversion, submission, timer expiry, results and review rendering.
 * It cannot check how the page looks: for that, open the file and add #selftest to the address. */
const fs = require('fs'), vm = require('vm');
const html = fs.readFileSync(process.argv[2], 'utf8');
const data = /<script id="test-data"[^>]*>([\s\S]*?)<\/script>/.exec(html)[1];
const code = /<script>([\s\S]*?)<\/script>/.exec(html)[1];
const D = JSON.parse(data);
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.log('  FAIL:', m); } };
function el() { const st = {};
  return new Proxy({}, { get(t, k) { if (k in st) return st[k]; if (typeof k === 'symbol') return undefined;
      if (k === 'classList') return { add() {}, remove() {}, toggle() {}, contains() { return false; } };
      if (k === 'style') return st.style || (st.style = { setProperty() {} }); if (k === 'dataset') return st.dataset || (st.dataset = {});
      if (k === 'length') return 0; if (k === 'textContent' || k === 'value' || k === 'innerHTML') return '';
      if (['querySelector', 'closest', 'appendChild', 'insertBefore', 'removeChild', 'createElement'].includes(k)) return () => el();
      if (['querySelectorAll', 'getElementsByTagName'].includes(k)) return () => [];
      if (k === 'getBoundingClientRect') return () => ({ left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0 });
      if (['addEventListener', 'removeEventListener', 'focus', 'click', 'remove', 'normalize', 'insertAdjacentHTML', 'setAttribute', 'removeAttribute', 'scrollIntoView', 'setPointerCapture'].includes(k)) return () => {};
      if (k === 'children' || k === 'childNodes') return []; if (k === 'parentNode' || k === 'firstChild') return null; return undefined; },
    set(t, k, v) { st[k] = v; return true; } }); }
const mem = {}; const timeouts = [];
const document = { getElementById: id => id === 'test-data' ? { textContent: data } : el(), querySelector: () => el(), querySelectorAll: () => [], createElement: () => el(), body: el(), documentElement: { style: { setProperty() {} } }, addEventListener() {} };
const ctx = { document, localStorage: { getItem: k => (k in mem ? mem[k] : null), setItem: (k, v) => { mem[k] = String(v); }, removeItem: k => { delete mem[k]; } },
  setTimeout: f => { timeouts.push(f); return 0; }, clearTimeout() {}, setInterval: () => 0, clearInterval() {}, getComputedStyle: () => ({ getPropertyValue: () => '16px' }), innerWidth: 1200, console };
ctx.window = ctx; vm.createContext(ctx);
try { vm.runInContext(code, ctx); } catch (e) { console.log('  FAIL: page script threw on load:', e.message); process.exit(1); }
const I = ctx.__ielts; ok(!!I, 'page exposes its test hooks');
const all = D.passages.map((_, i) => i), full = D.meta.scope !== 'single';
// band conversion against the table injected from Python (single source of truth)
for (let r = 0; r <= 40; r++) { const row = D.band_table.find(x => r >= x[0]); const want = row ? row[1] : null; ok(I.bandFor(r) === want, `band for raw ${r}`); }
[[15, 5], [23, 6], [30, 7], [35, 8]].forEach(([r, b]) => ok(I.bandFor(r) === b, `published anchor ${r} -> ${b}`));
function begin() { I.start({ parts: all, secs: full ? 3600 : 1200, label: 'Test' }); }
const keyOf = n => { const a = I.Q[n].key.answer; return Array.isArray(a) ? a[0] : a; };
function fillAll() { const S = I.state(); S.answers = {}; I.NUMS.forEach(n => { S.answers[n] = keyOf(n); }); return S; }
begin(); let S = fillAll(); let R = I.score();
ok(R.raw === I.NUMS.length && R.wrong === 0 && R.skipped === 0, `all keys score ${I.NUMS.length}/${I.NUMS.length}`);
if (full) ok(R.band === 9 && R.full === true, 'full 40/40 is band 9.0'); else ok(R.full === false && R.ind === 9, 'single-part perfect score gives an INDICATIVE 9.0, not a full band');
// one wrong, one blank
const ns = I.NUMS, g0 = I.Q[ns[0]].g; S.answers[ns[0]] = '__wrong__'; delete S.answers[ns[1]]; R = I.score();
ok(R.raw === ns.length - 2 && R.wrong === 1 && R.skipped === 1, 'one wrong + one blank are counted separately');
// normalisation: case, spaces, hyphens, punctuation
const txt = ns.find(n => I.Q[n].g.type === 'completion' && !I.Q[n].g.bank && typeof keyOf(n) === 'string' && /[a-z]/i.test(keyOf(n)));
if (txt) { fillAll(); const k = keyOf(txt); I.state().answers[txt] = '  ' + k.toUpperCase().replace(/ /g, '   ') + ' . '; ok(I.score().per[txt].status === 'ok', 'completion ignores case, extra spaces and trailing punctuation'); I.state().answers[txt] = k + 'x'; ok(I.score().per[txt].status === 'bad', 'a misspelt answer is wrong'); }
const hy = ns.find(n => typeof keyOf(n) === 'string' && keyOf(n).includes(' ') && I.Q[n].g.type === 'completion'); if (hy) { fillAll(); I.state().answers[hy] = keyOf(hy).replace(/ /g, '-'); ok(I.score().per[hy].status === 'ok', 'hyphen and space are treated alike'); }
const alt = ns.find(n => Array.isArray(I.Q[n].key.answer) && I.Q[n].key.answer.length > 1); if (alt) { fillAll(); I.state().answers[alt] = I.Q[alt].key.answer[1]; ok(I.score().per[alt].status === 'ok', 'accepted answer variants are marked correct'); }
// choose-N: order-independent, partial credit
const mg = ns.map(n => I.Q[n].g).find(g => g.type === 'mcq_multi');
if (mg) { fillAll(); const nums = mg.block.numbers, keys = nums.map(keyOf), S2 = I.state();
  S2.answers[nums[0]] = keys[1]; S2.answers[nums[1]] = keys[0]; ok(nums.every(n => I.score().per[n].status === 'ok'), 'choose-TWO accepts the letters in either order');
  const wrong = mg.block.options.map(o => o.l).find(l => !keys.includes(l)); S2.answers[nums[0]] = keys[0]; S2.answers[nums[1]] = wrong; const r2 = I.score();
  ok(nums.filter(n => r2.per[n].status === 'ok').length === 1, 'choose-TWO gives one mark for one correct letter'); }
// submit + results + review render without throwing; marks and band are consistent
begin(); fillAll(); let threw = null; try { I.submit(false); } catch (e) { threw = e; } ok(!threw, 'submit() and the results page render' + (threw ? ': ' + threw.message : ''));
ok(I.state().submitted === true && I.state().results.raw === ns.length, 'results stored after submit'); threw = null; try { I.enterReview(); I.showResults(); } catch (e) { threw = e; } ok(!threw, 'review and results re-render' + (threw ? ': ' + threw.message : ''));
// timer expiry
begin(); fillAll(); I.state().deadline = Date.now() - 1000; threw = null; try { I.tick(); } catch (e) { threw = e; } ok(!threw && I.state().submitted && I.state().results.timeUp === true, 'auto-submits when the deadline has passed');
// untimed attempt never expires
I.start({ parts: all, secs: null, label: 'Untimed' }); I.tick(); ok(I.state().submitted !== true, 'an untimed attempt does not auto-submit');
console.log(`${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
