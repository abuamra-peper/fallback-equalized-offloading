// Times the paper's local models on this device with ONNX Runtime Web (WebAssembly, SIMD, one thread).
// Plan: SESSIONS sessions with a pause between them. Each session has two parts:
//   busy:  ROUNDS rounds; in each round every model runs BLOCK times in a row, in a new random order
//   paced: one request per second, taking the three main models in turn, as each device does in the experiments
// Every single time is kept. Nothing is dropped.
import * as ort from './ort.mjs';

export const PLAN = { sessions: 3, pauseMs: 30000, warmup: 50, rounds: 4, block: 100, paced: 40, gapMs: 1000 };
export const MAIN = ['wisdm/local', 'speech/local', 'ucihar/local'];
const now = () => performance.now(), sleep = ms => new Promise(r => setTimeout(r, ms));
const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));

// Log-mel input of the speech models: same computation as features.py, without its float16 rounding
const mel = f => 2595 * Math.log10(1 + f / 700), NB = 257;
const edges = Array.from({ length: 42 }, (_, i) => 700 * (10 ** ((mel(20) + (mel(7600) - mel(20)) * i / 41) / 2595) - 1));
const FB = Array.from({ length: 40 }, (_, i) => Float32Array.from({ length: NB }, (_, k) => {
  const f = 8000 * k / 256; return Math.max(0, Math.min((f - edges[i]) / (edges[i + 1] - edges[i]), (edges[i + 2] - f) / (edges[i + 2] - edges[i + 1])));
}));
const SPAN = FB.map(b => { let a = 0, z = NB; while (a < NB && !b[a]) a++; while (z > a && !b[z - 1]) z--; return [a, z]; });
const WIN = Float32Array.from({ length: 400 }, (_, i) => .5 - .5 * Math.cos(2 * Math.PI * i / 399));
const COS = Float64Array.from({ length: 256 }, (_, i) => Math.cos(2 * Math.PI * i / 512)), SIN = Float64Array.from({ length: 256 }, (_, i) => -Math.sin(2 * Math.PI * i / 512));
const REV = Uint16Array.from({ length: 512 }, (_, i) => { let r = 0; for (let b = 0; b < 9; b++) r |= (i >> b & 1) << (8 - b); return r; });
const re = new Float64Array(512), im = new Float64Array(512), power = new Float64Array(NB);
export function logmel(x) {
  const out = new Float32Array(98 * 40);
  for (let t = 0; t < 98; t++) {
    for (let i = 0; i < 512; i++) { const j = REV[i]; re[i] = j < 400 ? x[t * 160 + j] / 32768 * WIN[j] : 0; im[i] = 0; }
    for (let n = 2; n <= 512; n *= 2) for (let h = n / 2, s = 512 / n, a = 0; a < 512; a += n) for (let k = 0; k < h; k++) {
      const p = a + k, q = p + h, c = COS[k * s], d = SIN[k * s], u = re[q] * c - im[q] * d, v = re[q] * d + im[q] * c;
      re[q] = re[p] - u; im[q] = im[p] - v; re[p] += u; im[p] += v;
    }
    for (let k = 0; k < NB; k++) power[k] = re[k] * re[k] + im[k] * im[k];
    for (let m = 0; m < 40; m++) { let e = 0; for (let k = SPAN[m][0]; k < SPAN[m][1]; k++) e += power[k] * FB[m][k]; out[t * 40 + m] = Math.log(e + 1e-6); }
  }
  return out;
}

async function deviceInfo() {
  const d = { userAgent: navigator.userAgent, cores: navigator.hardwareConcurrency, memoryGB: navigator.deviceMemory ?? null, isolated: self.crossOriginIsolated };
  try { d.ua = await navigator.userAgentData.getHighEntropyValues(['model', 'platform', 'platformVersion', 'fullVersionList', 'architecture', 'bitness']); } catch { d.ua = null; }
  try { const g = document.createElement('canvas').getContext('webgl'), e = g.getExtension('WEBGL_debug_renderer_info'); d.gpu = g.getParameter(e ? e.UNMASKED_RENDERER_WEBGL : g.RENDERER); } catch { d.gpu = null; }
  return d;
}
async function battery() { try { const b = await navigator.getBattery(); return { level: b.level, charging: b.charging }; } catch { return null; } }
function timerStep() {                                                     // smallest step of the browser clock, in ms
  let best = Infinity; for (let i = 0; i < 50; i++) { const a = now(); let b = a; while (b === a) b = now(); best = Math.min(best, b - a); } return best;
}

export async function prepare(onProgress) {
  const get = async (url, label) => {
    const r = await fetch(url); if (!r.ok) throw Error(`${url}: ${r.status}`);
    const parts = [], rd = r.body.getReader(); let n = 0;
    for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; onProgress(label, n); }
    return new Uint8Array(await new Blob(parts).arrayBuffer());
  };
  const data = JSON.parse(new TextDecoder().decode(await get('./data.json', 'data')));
  ort.env.wasm.wasmBinary = (await get('./ort.wasm', 'runtime')).buffer; ort.env.wasm.numThreads = 1;
  const X = {};
  for (const [k, v] of Object.entries(data.inputs)) {
    const b = bytes(v.data).buffer, size = v.shape.reduce((a, c) => a * c, 1);
    X[k] = Array.from({ length: v.n }, (_, i) => k === 'speech' ? new Int16Array(b, i * size * 2, size) : new Float32Array(b, i * size * 4, size));
  }
  const models = [];
  for (const m of data.models) {
    const s = await ort.InferenceSession.create(bytes(m.onnx), { executionProviders: ['wasm'] });
    const shape = m.dataset === 'speech' ? [1, 98, 40] : [1, ...data.inputs[m.dataset].shape];
    // one request: raw input to class; f is the time after feature extraction (speech only)
    const run = async i => {
      const raw = X[m.dataset][i % X[m.dataset].length], a = now(), x = m.dataset === 'speech' ? logmel(raw) : raw, f = now();
      const y = (await s.run({ x: new ort.Tensor('float32', x, shape) })).logits.data, z = now();
      return { total: z - a, feature: f - a, y };
    };
    let worst = 0, same = 0;                                               // are the answers those of native ONNX Runtime?
    for (let i = 0; i < m.ref.length; i++) {
      const { y } = await run(i), r = m.ref[i]; r.forEach((v, k) => worst = Math.max(worst, Math.abs(v - y[k])));
      same += y.indexOf(Math.max(...y)) === r.indexOf(Math.max(...r));
    }
    models.push({ name: m.name, sha256: m.sha256, run, check: { same, of: m.ref.length, worst_logit_difference: worst } });
  }
  return { models, device: await deviceInfo(), timer_step_ms: timerStep(), runtime: 'onnxruntime-web ' + ort.env.versions.web + ' wasm simd 1 thread' };
}

export async function session(p, k, tick, plan = PLAN) {
  const out = { session: k, started: new Date().toISOString(), battery_before: await battery(), hidden: document.hidden, busy: {}, busy_feature: {}, blocks: {}, order: [], paced: {}, paced_feature: {}, paced_late: [] };
  const hide = () => { if (document.hidden) out.hidden = true; }; document.addEventListener('visibilitychange', hide);
  const r3 = v => Math.round(v * 1000) / 1000;
  for (const m of p.models) { out.busy[m.name] = []; out.busy_feature[m.name] = []; out.blocks[m.name] = []; for (let i = 0; i < plan.warmup; i++) await m.run(i); }
  const steps = plan.rounds * p.models.length + plan.paced * MAIN.length; let done = 0;
  for (let r = 0; r < plan.rounds; r++) {
    const order = p.models.map(m => [Math.random(), m]).sort((a, b) => a[0] - b[0]).map(v => v[1]); out.order.push(order.map(m => m.name));
    for (const m of order) {
      const t = [], f = [], a = now(); for (let i = 0; i < plan.block; i++) { const v = await m.run(i); t.push(v.total); f.push(v.feature); }
      out.blocks[m.name].push(r3((now() - a) / plan.block)); out.busy[m.name].push(...t.map(r3)); out.busy_feature[m.name].push(...f.map(r3));
      tick(++done / steps); await sleep(20);
    }
  }
  const main = MAIN.map(n => p.models.find(m => m.name === n)); for (const m of main) { out.paced[m.name] = []; out.paced_feature[m.name] = []; }
  let due = now() + plan.gapMs;
  for (let i = 0; i < plan.paced * main.length; i++) {
    await sleep(Math.max(0, due - now())); out.paced_late.push(r3(now() - due)); due = Math.max(due + plan.gapMs, now());
    const m = main[i % main.length], v = await m.run(i); out.paced[m.name].push(r3(v.total)); out.paced_feature[m.name].push(r3(v.feature)); tick(++done / steps);
  }
  document.removeEventListener('visibilitychange', hide); out.battery_after = await battery(); out.ended = new Date().toISOString(); return out;
}
