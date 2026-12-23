// The building kit for things. Every size is in metres; y = 0 is the ground. Colours are palette names or '#rrggbb'.
import * as THREE from 'three';
import { mergeGeometries } from '../vendor/utils/BufferGeometryUtils.js';
const mats = new Map(), signs = new Map();
export function makeKit(palette) {
  const mat = c => { const k = palette[c] || c; if (!mats.has(k)) mats.set(k, new THREE.MeshLambertMaterial({ color: k })); return mats.get(k); };
  const mesh = (g, c) => { const m = new THREE.Mesh(g, mat(c)); m.castShadow = m.receiveShadow = true; return m; };
  const put = (m, x, y, z) => { m.position.set(x, y, z); return m; };
  const kit = {
    THREE,
    group: (...parts) => { const g = new THREE.Group(); if (parts.length) g.add(...parts); return g; },
    // box and cylinder stand ON y (their base), not around it
    box: (w, h, d, colour, x = 0, y = 0, z = 0) => put(mesh(new THREE.BoxGeometry(w, h, d), colour), x, y + h / 2, z),
    cylinder: (r, h, colour, x = 0, y = 0, z = 0, sides = 10) => put(mesh(new THREE.CylinderGeometry(r, r, h, sides), colour), x, y + h / 2, z),
    cone: (r, h, colour, x = 0, y = 0, z = 0, sides = 8) => put(mesh(new THREE.ConeGeometry(r, h, sides), colour), x, y + h / 2, z),
    ball: (r, colour, x = 0, y = 0, z = 0) => put(mesh(new THREE.IcosahedronGeometry(r, 1), colour), x, y, z),
    // flat words, readable from the front (+z side)
    sign: (text, w, h, ink = '#ffffff', back = '#1c3f94', x = 0, y = 2.6, z = 0) => {
      const key = [text, w, h, ink, back].join('|');
      if (!signs.has(key)) { const c = document.createElement('canvas'); c.height = 64; c.width = Math.min(512, Math.round(64 * w / h)); const q = c.getContext('2d'); q.fillStyle = back; q.fillRect(0, 0, c.width, 64); q.fillStyle = ink; q.font = 'bold 40px system-ui,sans-serif'; q.textAlign = 'center'; q.textBaseline = 'middle'; q.fillText(text, c.width / 2, 34, c.width - 12); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; signs.set(key, new THREE.MeshLambertMaterial({ map: t })); }
      const m = put(new THREE.Mesh(new THREE.PlaneGeometry(w, h), signs.get(key)), x, y, z); m.userData.soft = true; return m;
    },
    tree: (h = 6, leaves = 'leaves_green', x = 0, z = 0) => put(kit.group(kit.cylinder(h * .025, h * .5, 'trunk', 0, 0, 0, 5), kit.ball(h * .28, leaves, 0, h * .66, 0)), x, 0, z),
    lamp: (x = 0, z = 0, h = 6) => put(kit.group(kit.cylinder(.06, h, 'metal_dark', 0, 0, 0, 6), kit.box(.5, .12, .25, 'sign_white', .2, h, 0)), x, 0, z),
    bench: (x = 0, z = 0) => put(kit.group(kit.box(1.6, .08, .45, 'wood', 0, .42), kit.box(1.6, .4, .06, 'wood', 0, .55, -.22), kit.box(.08, .42, .4, 'metal_dark', -.65), kit.box(.08, .42, .4, 'metal_dark', .65)), x, 0, z),
    person: (top = 'car_red', legs = 'metal_dark', x = 0, z = 0) => { const g = put(kit.group(kit.box(.2, .8, .22, legs, -.13), kit.box(.2, .8, .22, legs, .13), kit.box(.52, .65, .28, top, 0, .8), kit.ball(.17, '#c99a7a', 0, 1.65)), x, 0, z); g.userData.legs = [g.children[0], g.children[1]]; return g; },
  };
  return kit;
}
// Join a finished thing into one mesh with coloured corners: one draw call however many parts it has. Signs stay separate.
const bakedMaterial = new THREE.MeshLambertMaterial({ vertexColors: true });
export function bake(o) {
  o.updateMatrixWorld(true); const solid = [], out = new THREE.Group();
  o.traverse(m => {
    if (!m.isMesh) return; const g = (m.geometry.index ? m.geometry.toNonIndexed() : m.geometry.clone()).applyMatrix4(m.matrixWorld);
    if (m.material.map) { const s = new THREE.Mesh(g, m.material); s.userData.soft = true; out.add(s); return; }
    g.deleteAttribute('uv'); const n = g.attributes.position.count, c = new Float32Array(n * 3); for (let i = 0; i < n; i++) m.material.color.toArray(c, i * 3); g.setAttribute('color', new THREE.BufferAttribute(c, 3)); solid.push(g);
  });
  if (solid.length) { const m = new THREE.Mesh(mergeGeometries(solid), bakedMaterial); m.castShadow = m.receiveShadow = true; out.add(m); } return out;
}
// test
