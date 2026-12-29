import { fetchBytes, store, Local, block } from './run.js';
const $ = i => document.getElementById(i), say = t => $('state').textContent = t, sleep = ms => new Promise(r => setTimeout(r, ms));
// The progress picture is a playing video, because Chrome keeps the screen on while a large video plays. It is redrawn every five seconds.
const cv = Object.assign(document.createElement('canvas'), { width: 480, height: 480 }), g = cv.getContext('2d'); let shown = 0;
const draw = f => { shown = f; const c = getComputedStyle(document.body); g.fillStyle = c.backgroundColor; g.fillRect(0, 0, 480, 480); g.lineWidth = 30; g.strokeStyle = '#88b8c8'; g.beginPath(); g.arc(240, 240, 200, 0, 7); g.stroke(); g.strokeStyle = '#ff2e7e'; g.beginPath(); g.arc(240, 240, 200, -Math.PI / 2, -Math.PI / 2 + 2 * Math.PI * f); g.stroke(); g.fillStyle = c.color; g.font = '600 96px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(Math.round(f * 100) + '%', 240, 246); };
const quick = new URLSearchParams(location.search).get('n');                // test runs only: fewer requests
const done = new Set(), names = { near: 'القياس الأول', far: 'القياس الثاني' }; let plan, local;
const buttons = on => { for (const p of ['near', 'far']) { $(p).disabled = !on || done.has(p); if (done.has(p)) $(p).textContent = names[p] + ': انتهى'; } };
try {
  plan = JSON.parse(new TextDecoder().decode(await fetchBytes('plan.json'))); local = new Local();
  const wasm = await fetchBytes('ort.wasm', n => say(`جارٍ التحميل… ${Math.round(n / 13961845 * 100)}%`)), models = {}; for (const d of ['wisdm', 'speech']) models[d] = await fetchBytes(d + '_local.onnx');
  await local.init(wasm, models); say('جاهز'); buttons(true);
} catch (e) { console.error(e); say('تعذّر التحميل. صوّر هذه الرسالة: ' + e.message); }

for (const pos of ['near', 'far']) $(pos).addEventListener('click', async () => {
  buttons(false); $('tips').hidden = true; const v = $('v'); v.hidden = false; draw(0); try { v.srcObject ??= cv.captureStream(); await v.play(); } catch (e) { console.error(e); }
  try {
    const c = navigator.connection, run = `${pos}-${Date.now()}`; say('جارٍ تجهيز البيانات…'); const inputs = {}, S = plan.positions[pos];
    for (const s of S) for (const [d, r] of Object.entries(s.requests)) inputs[r.file] = await fetchBytes(r.file);
    await store({ type: 'start', run, position: pos, at: new Date().toISOString(), quick, phone: { userAgent: navigator.userAgent, cores: navigator.hardwareConcurrency, connection: c ? { type: c.type, effectiveType: c.effectiveType } : null }, model_sha256: plan.model_sha256 });
    const jobs = S.flatMap(s => s.order.map(([d, p]) => ({ s, d, p }))), total = jobs.length; let extra = 0;
    for (let k = 0; k < jobs.length; k++) {
      const { s, d, p } = jobs[k]; let q = s.requests[d]; if (quick) q = { ...q, items: q.items.slice(0, +quick), deadlines: q.deadlines.slice(0, +quick) };
      say(`جارٍ القياس (${Math.min(k + 1, total)} من ${total}). أبقِ الشاشة مضاءة.`);
      const r = await block(plan, local, d, p, q, inputs[s.requests[d].file], f => draw(Math.min(1, (k + f) / jobs.length)));
      await store({ type: 'block', run, position: pos, session: s.session, number: k + 1, at: new Date().toISOString(), ...r });
      if (r.hidden && extra < 3) { extra++; jobs.push(jobs[k]); }           // planned rule: a block with a hidden page is kept, flagged and repeated at the end
      await sleep(1000);
    }
    await store({ type: 'end', run, position: pos, at: new Date().toISOString() }); done.add(pos); draw(1);
    say(pos === 'near' ? 'انتهى القياس الأول. انتقل إلى مكان بعيد عن الراوتر ثم اضغط القياس الثاني.' : 'انتهى القياس. ارجع إلى الحاسوب.');
  } catch (e) { console.error(e); say('توقف القياس. صوّر هذه الرسالة: ' + e.message); }
  buttons(true);
});
