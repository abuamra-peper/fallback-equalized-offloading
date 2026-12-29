// Device side of the Wi-Fi test: one request per second, policies B2 (always send) and B6 (adaptive, edge only).
// Order of events, as in device.py: B2 sends at the arrival, and the local answer is computed at the same time; B6 waits for the local answer, decides, then sends.
// Only facts are recorded. Deadlines and fallback are applied later (analyse.py), and B1 is computed from the logged local answers.
import { Tier, decideB6 } from './policy.js';
const now = () => performance.now(), sleep = ms => new Promise(r => setTimeout(r, Math.max(0, ms)));
const PAYLOAD = { wisdm: 4800, speech: 32000 }, DATA = 0, HEARTBEAT = 1, PRIME = 2;
const base = location.href.replace(/[^/]*$/, ''), wsBase = base.replace(/^http/, 'ws');

export async function fetchBytes(name, tick) {
  const r = await fetch(base + name); if (!r.ok) throw Error(`${name}: ${r.status}`);
  const parts = [], rd = r.body.getReader(); let n = 0; for (;;) { const { done, value } = await rd.read(); if (done) break; parts.push(value); n += value.length; tick?.(n); }
  return new Blob(parts).arrayBuffer();
}
function open(path, onmessage, onclose) {
  return new Promise((ok, bad) => { const s = new WebSocket(wsBase + path); s.binaryType = 'arraybuffer'; s.onopen = () => { s.onclose = onclose; ok(s); }; s.onerror = () => bad(Error('no connection')); s.onmessage = onmessage; });
}
async function openRetry(path, onmessage, onclose, tries = 60) { for (let k = 1; ; k++) try { return await open(path, onmessage, onclose); } catch (e) { if (k >= tries) throw e; await sleep(1000); } }
function message(kind, id, payload) {
  const n = payload ? payload.byteLength : 0, b = new Uint8Array(12 + n), v = new DataView(b.buffer); v.setUint8(0, kind); v.setUint32(4, id, true); v.setUint32(8, n, true);
  if (n) b.set(new Uint8Array(payload.buffer, payload.byteOffset, n), 12); return b;
}

export async function store(record) {                                       // one record to the computer; keeps trying, so a lost connection loses no results
  for (let k = 0; ; k++) try {
    await new Promise((ok, bad) => { const s = new WebSocket(wsBase + 'results'), t = setTimeout(() => { s.close(); bad(Error('timeout')); }, 15000); s.onopen = () => s.send(JSON.stringify(record)); s.onmessage = () => { clearTimeout(t); s.close(); ok(); }; s.onerror = () => { clearTimeout(t); bad(Error('no connection')); }; });
    return;
  } catch (e) { if (k > 200) throw e; await sleep(2000); }
}

export class Local {                                                       // the local model in its worker
  constructor() { this.w = new Worker(base + 'worker.js', { type: 'module' }); this.wait = new Map(); }
  init(wasm, models) { return new Promise((ok, bad) => { this.w.onerror = e => bad(Error('worker: ' + e.message)); this.w.onmessage = ({ data }) => { if (data.error) bad(Error(data.error)); else if (data.ready) ok(); else { this.wait.get(data.id)(data); this.wait.delete(data.id); } }; this.w.postMessage({ wasm, models }, [wasm]); }); }
  run(id, ds, x) { const c = x.slice(); return new Promise(r => { this.wait.set(id, r); this.w.postMessage({ id, ds, x: c }, [c.buffer]); }); }   // only this input: posting a view would copy the whole file of the session
}

export async function block(plan, local, ds, policy, req, X, tick) {
  const n = req.items.length, size = PAYLOAD[ds] / (ds === 'speech' ? 2 : 4), raw = i => ds === 'speech' ? new Int16Array(X, i * PAYLOAD[ds], size) : new Float32Array(X, i * PAYLOAD[ds], size);
  const edge = new Tier(PAYLOAD[ds], plan.nominal.rate_bps, plan.nominal.rtt_s, plan.nominal.service_s, plan.timeout_s);
  const nan = () => new Array(n).fill(null), R = { t: nan(), t_gen: nan(), t_local: nan(), local_run: nan(), t_decide: nan(), decide: nan(), sent: new Array(n).fill(0), t_send: nan(), t_reply: nan(), pred: nan(), server_q: nan(), server_s: nan(), local_pred: nan() };
  const beats = [], events = []; let primed = false, over = false, hidden = document.hidden, bytesUp = 0, bytesDown = 0;
  const hide = () => { if (document.hidden) hidden = true; }; document.addEventListener('visibilitychange', hide);
  const got = m => {
    const t = now(), v = new DataView(m.data), kind = v.getUint8(0), k = v.getInt16(2, true), id = v.getUint32(4, true);
    if (kind === PRIME) { primed = true; return; } bytesDown += 22;           // 20-byte message and 2-byte WebSocket header
    if (kind === HEARTBEAT) { edge.heartbeatReply(id, t / 1000); if (beats[id]) beats[id][1] = t; return; }
    edge.reply(id, t / 1000); R.t_reply[id] = t; R.pred[id] = k; R.server_q[id] = v.getUint32(12, true); R.server_s[id] = v.getUint32(16, true);
  };
  const socks = {}; const link = async name => { const s = await openRetry(name, got, () => { if (!over) { events.push(['closed', name, now()]); socks[name] = null; link(name).then(() => events.push(['open', name, now()]), () => { }); } }); socks[name] = s; };
  await link(ds); await link('heartbeat'); const conn = { data: ds, hb: 'heartbeat' };
  socks[conn.data].send(message(PRIME, 0, raw(0))); for (let i = 0; i < 20; i++) await local.run(-1 - i, ds, raw(i % n)); for (let k = 0; k < 50 && !primed; k++) await sleep(100);
  decideB6(plan.cal[ds], plan.b6[ds], new Array(ds === 'speech' ? 35 : 18).fill(0).map((_, i) => i / 9), 1, now() / 1000, new Tier(PAYLOAD[ds], 2e7, .01, .002, 5));

  const T0 = now() + 1500; let beat = 0, seq = 0;
  const beating = (async () => { while (!over) { const due = T0 - 1000 + beat * plan.heartbeat_s * 1000 + 250; await sleep(due - now()); if (over) break; const id = beat++, t = now(); beats[id] = [t, null]; edge.heartbeatSent(id, t / 1000); if (socks.heartbeat) { socks.heartbeat.send(message(HEARTBEAT, id)); bytesUp += 18; } } })();   // 12 bytes + 6 header
  const transmit = (i, t) => { R.sent[i] = 1; edge.sent(i, t / 1000); if (!socks[ds]) return; R.t_send[i] = now(); socks[ds].send(message(DATA, i, raw(i))); bytesUp += 12 + PAYLOAD[ds] + 8; };       // a request made while the connection is down is lost
  const one = async i => {
    R.t_gen[i] = now(); if (policy === 'B2') { R.t_decide[i] = R.t_gen[i]; R.decide[i] = 0; transmit(i, R.t_gen[i]); }
    const a = await local.run(i, ds, raw(i)); R.t_local[i] = now(); R.local_run[i] = a.run_ms; R.local_pred[i] = a.z.indexOf(Math.max(...a.z));
    if (policy === 'B6') { const s = now(), j = decideB6(plan.cal[ds], plan.b6[ds], a.z, req.deadlines[i] - (s - R.t[i]) / 1000, s / 1000, edge), e = now(); R.t_decide[i] = e; R.decide[i] = e - s; if (j) transmit(i, e); }
  };
  const all = []; for (let i = 0; i < n; i++) { R.t[i] = T0 + i * plan.gap_s * 1000; await sleep(R.t[i] - now()); all.push(one(i)); if (i % 5 === 4) setTimeout(() => tick((i + 1) / n), 600); }
  await Promise.all(all); for (let k = 0; k < plan.drain_s * 10 && R.sent.some((s, i) => s && R.t_send[i] !== null && R.t_reply[i] === null); k++) await sleep(100);
  over = true; await beating; for (const s of Object.values(socks)) s?.close(); document.removeEventListener('visibilitychange', hide);
  const r = v => v === null ? null : Math.round((v - T0) * 100) / 100; for (const k of ['t', 't_gen', 't_local', 't_decide', 't_send', 't_reply']) R[k] = R[k].map(r);
  for (const k of ['local_run', 'decide']) R[k] = R[k].map(v => v === null ? null : Math.round(v * 100) / 100);
  return { dataset: ds, policy, hidden, primed, bytes_up: bytesUp, bytes_down: bytesDown, events: events.map(e => [e[0], e[1], r(e[2])]), beats: beats.map(b => [r(b[0]), r(b[1])]), items: req.items, deadlines: req.deadlines, ...R };
}
