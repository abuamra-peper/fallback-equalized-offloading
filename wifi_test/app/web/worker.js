// The local model, in a thread of its own so that a running inference does not delay the time stamps of replies. ONNX Runtime Web, one thread.
import * as ort from './ort.mjs';
import { logmel } from './bench.js';
const nets = {}, SHAPE = { wisdm: [1, 200, 6], speech: [1, 98, 40] };
onmessage = async ({ data: m }) => {
  try {
    if (m.wasm) {
      ort.env.wasm.wasmBinary = m.wasm; ort.env.wasm.numThreads = 1;
      for (const [ds, b] of Object.entries(m.models)) nets[ds] = await ort.InferenceSession.create(new Uint8Array(b), { executionProviders: ['wasm'] });
      postMessage({ ready: true }); return;
    }
    const a = performance.now(), x = m.ds === 'speech' ? logmel(m.x) : m.x;
    const z = (await nets[m.ds].run({ x: new ort.Tensor('float32', x, SHAPE[m.ds]) })).logits.data;
    postMessage({ id: m.id, z: Array.from(z), run_ms: performance.now() - a });
  } catch (e) { postMessage({ error: String(e) }); }
};
