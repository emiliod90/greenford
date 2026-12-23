// Small glTF reader and writer. A "bag" is { materialName: number[] } holding plain triangles (x,y,z per corner).
import fs from 'fs';
export function readTriangles(file) {
  const d = fs.readFileSync(file), n = d.readUInt32LE(12), j = JSON.parse(d.subarray(20, 20 + n)), b = d.subarray(28 + n), out = [];
  const acc = i => {
    const a = j.accessors[i], v = j.bufferViews[a.bufferView], o = b.byteOffset + (v.byteOffset || 0) + (a.byteOffset || 0);
    const T = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType];
    return new T(b.buffer.slice(o, o + a.count * { SCALAR: 1, VEC3: 3 }[a.type] * T.BYTES_PER_ELEMENT));
  };
  for (const nd of j.nodes) if (nd.mesh != null) for (const p of j.meshes[nd.mesh].primitives) {
    const P = acc(p.attributes.POSITION), I = p.indices != null ? acc(p.indices) : null, c = I ? I.length : P.length / 3, t = new Float32Array(c * 3);
    for (let k = 0; k < c; k++) { const s = (I ? I[k] : k) * 3; t[k * 3] = P[s]; t[k * 3 + 1] = P[s + 1]; t[k * 3 + 2] = P[s + 2]; }
    out.push([j.materials[p.material].name, t]);
  }
  return out;
}
export function writeGlb(file, bag) {
  const acc = [], views = [], prims = [], parts = []; let off = 0;
  const add = (arr, type, extra) => {
    const buf = Buffer.from(arr.buffer, arr.byteOffset, arr.byteLength);
    views.push({ buffer: 0, byteOffset: off, byteLength: buf.length }); parts.push(buf); off += buf.length;
    acc.push({ bufferView: views.length - 1, componentType: 5126, count: arr.length / 3, type, ...extra }); return acc.length - 1;
  };
  const names = Object.keys(bag).filter(k => bag[k].length);
  names.forEach((name, material) => {
    const P = Float32Array.from(bag[name]), N = new Float32Array(P.length), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let i = 0; i < P.length; i += 9) {
      const u = [0, 1, 2].map(q => P[i + 3 + q] - P[i + q]), v = [0, 1, 2].map(q => P[i + 6 + q] - P[i + q]);
      const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], l = Math.hypot(...n) || 1;
      for (let c = 0; c < 9; c++) { N[i + c] = n[c % 3] / l; lo[c % 3] = Math.min(lo[c % 3], P[i + c]); hi[c % 3] = Math.max(hi[c % 3], P[i + c]); }
    }
    prims.push({ attributes: { POSITION: add(P, 'VEC3', { min: lo, max: hi }), NORMAL: add(N, 'VEC3') }, material });
  });
  let js = Buffer.from(JSON.stringify({ asset: { version: '2.0' }, scene: 0, scenes: [{ nodes: [0] }], nodes: [{ mesh: 0 }], meshes: [{ primitives: prims }], materials: names.map(name => ({ name })), accessors: acc, bufferViews: views, buffers: [{ byteLength: off }] }));
  js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 32)]);
  const h = Buffer.alloc(20), h2 = Buffer.alloc(8);
  h.writeUInt32LE(0x46546c67, 0); h.writeUInt32LE(2, 4); h.writeUInt32LE(28 + js.length + off, 8); h.writeUInt32LE(js.length, 12); h.writeUInt32LE(0x4e4f534a, 16);
  h2.writeUInt32LE(off, 0); h2.writeUInt32LE(0x004e4942, 4);
  fs.writeFileSync(file, Buffer.concat([h, js, h2, ...parts]));
}
// Split triangles into square tiles so the game only draws what is near.
export function tile(bags, size = 260) {
  const out = {};
  for (const [name, t] of bags) for (let i = 0; i < t.length; i += 9) {
    const k = Math.floor((t[i] + t[i + 3] + t[i + 6]) / 3 / size) + '_' + Math.floor((t[i + 2] + t[i + 5] + t[i + 8]) / 3 / size);
    const m = (out[k] ??= {})[name] ??= []; for (let c = 0; c < 9; c++) m.push(t[i + c]);
  }
  return out;
}
