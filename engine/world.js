// Loads areas when the player is near, drops them when far, and answers "what is solid here?"
import * as THREE from 'three';
import { GLTFLoader } from '../vendor/three/GLTFLoader.js';
import { MeshoptDecoder } from '../vendor/three/meshopt_decoder.module.js';
import { MeshBVH } from '../vendor/three-mesh-bvh.js';
import { makeKit, bake } from './kit.js';

export const AREAS = ['greenford', 'northolt', 'horsenden', 'sudbury-hill'];
const LOAD = 350, DROP = 800;
const loader = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
const shared = await (await fetch('engine/palette.json')).json();
export const worldMaterial = new THREE.MeshLambertMaterial({ vertexColors: true, side: THREE.DoubleSide });
const kit = makeKit(shared);

// One mesh per tile: every surface becomes a colour on the corners, so a tile costs one draw call.
// Anything of the base above ankle height inside a "clear" circle is left out, to make room for something new.
const cleared = (clear, x, y, z) => y > .2 && clear.some(c => Math.hypot(x - c.x, z - c.z) < c.r);
function flatten(scene, palette, clear) {
  const parts = []; let nv = 0, ni = 0; scene.updateMatrixWorld(true);
  scene.traverse(m => { if (m.isMesh) { parts.push(m); nv += m.geometry.attributes.position.count; ni += m.geometry.index.count; } });
  const P = new Float32Array(nv * 3), C = new Uint8Array(nv * 3), N = new Int8Array(nv * 3), I = nv > 65535 ? new Uint32Array(ni) : new Uint16Array(ni), v = new THREE.Vector3(), nm = new THREE.Matrix3(), col = new THREE.Color();
  let o = 0, k = 0;
  for (const m of parts) {
    const g = m.geometry, p = g.attributes.position, n = g.attributes.normal, ix = g.index, name = m.material.name; nm.getNormalMatrix(m.matrixWorld);
    if (!palette[name]) console.warn('no colour for', name); col.set(palette[name] || '#ff00ff'); const c = [col.r, col.g, col.b].map(q => Math.round(q * 255));
    for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld).toArray(P, (o + i) * 3); v.fromBufferAttribute(n, i).applyMatrix3(nm).normalize(); N.set([v.x * 127, v.y * 127, v.z * 127], (o + i) * 3); C.set(c, (o + i) * 3); }
    for (let i = 0; i < ix.count; i += 3) { const t = [0, 1, 2].map(q => ix.getX(i + q) + o), mid = q => (P[t[0] * 3 + q] + P[t[1] * 3 + q] + P[t[2] * 3 + q]) / 3; if (clear.length && cleared(clear, mid(0), mid(1), mid(2))) continue; for (const q of t) I[k++] = q; } o += p.count; g.dispose();
  }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3, true)); g.setAttribute('color', new THREE.BufferAttribute(C, 3, true)); g.setIndex(new THREE.BufferAttribute(k < ni ? I.slice(0, k) : I, 1)); return g;
}

function plantTrees(list, palette) {
  const g = new THREE.Group(); if (!list.length) return g;
  const trunk = new THREE.CylinderGeometry(.1, .16, 1, 5).translate(0, .5, 0), crown = new THREE.IcosahedronGeometry(1, 0), m = new THREE.Matrix4(), col = new THREE.Color();
  const cells = {}; for (const t of list) (cells[Math.floor(t[0] / 300) + '_' + Math.floor(t[1] / 300)] ??= []).push(t);
  for (const c of Object.values(cells)) {
    const a = new THREE.InstancedMesh(trunk, new THREE.MeshLambertMaterial({ color: palette.trunk }), c.length), b = new THREE.InstancedMesh(crown, new THREE.MeshLambertMaterial(), c.length);
    c.forEach(([x, z, h], i) => { a.setMatrixAt(i, m.makeScale(1, h * .5, 1).setPosition(x, 0, z)); b.setMatrixAt(i, m.makeScale(h * .3, h * .36, h * .3).setPosition(x, h * .66, z)); b.setColorAt(i, col.set(i % 3 ? palette.leaves_green : palette.leaves_light)); });
    a.castShadow = b.castShadow = true; a.computeBoundingSphere(); b.computeBoundingSphere(); g.add(a, b);
  }
  return g;
}

export async function makeWorld(scene) {
  const areas = {};
  await Promise.all(AREAS.map(async id => areas[id] = { id, ...await (await fetch(`areas/${id}/area.json`)).json(), state: 'off', solids: [], live: [] }));
  const gap = (a, x, z) => Math.hypot(Math.max(a.bounds.west - x, x - a.bounds.east, 0), Math.max(-a.bounds.north - z, z + a.bounds.south, 0));

  async function load(a) {
    a.state = 'loading'; a.group = new THREE.Group(); a.group.name = a.id; const palette = { ...shared, ...a.palette };
    scene.add(a.group);
    await Promise.all(a.base.map(async f => {
      const g = flatten((await loader.loadAsync(`areas/${a.id}/base/${f}`)).scene, palette, a.clear), mesh = new THREE.Mesh(g, worldMaterial);
      mesh.castShadow = mesh.receiveShadow = true; mesh.matrixAutoUpdate = false; a.group.add(mesh);
      if (f.startsWith('solid')) addSolid(a, g);
    }));
    a.group.add(plantTrees((await (await fetch(`areas/${a.id}/base/trees.json`)).json()).filter(([x, z]) => !cleared(a.clear, x, 1, z)), palette));
    for (const name of a.things) try { // one broken thing must never take the world down
      const t = (await import(`../areas/${a.id}/things/${name}.js`)).default, o = t.build(kit), [x, z] = t.at;
      const place = t.update ? o : bake(o); place.position.set(x, t.height ?? 0, z); place.rotation.y = (180 - (t.facing ?? 180)) * Math.PI / 180; place.updateMatrixWorld(true); a.group.add(place);
      if (t.update) a.live.push({ t, o: place, name });
      else if (t.solid !== false) place.traverse(m => { if (m.isMesh && !m.userData.soft) addSolid(a, m.geometry.clone().applyMatrix4(m.matrixWorld)); });
    } catch (e) { console.error(`thing "${name}" in ${a.id} is broken:`, e); }
    a.state = 'on';
  }
  function addSolid(a, g) { a.solids.push(new MeshBVH(g)); g.computeBoundingBox(); a.solids.at(-1).box = g.boundingBox; }
  function drop(a) { scene.remove(a.group); a.group.traverse(o => { o.geometry?.dispose(); if (o.isInstancedMesh) o.dispose(); }); a.group = null; a.solids = []; a.live = []; a.state = 'off'; }

  return {
    areas,
    at: (x, z) => Object.values(areas).find(a => gap(a, x, z) == 0),
    async near(x, z) { await Promise.all(Object.values(areas).map(a => { const d = gap(a, x, z); if (a.state == 'off' && d < LOAD) return load(a); if (a.state == 'on' && d > DROP) drop(a); })); },
    solids: box => Object.values(areas).flatMap(a => a.solids.filter(s => s.box.intersectsBox(box))),
    update(dt, time, player) { for (const a of Object.values(areas)) for (let i = a.live.length; i--;) { const { t, o, name } = a.live[i]; if (o.position.distanceTo(player) > 250) continue; try { t.update(o, dt, { time, player }); } catch (e) { console.error(`thing "${name}" stopped:`, e); a.live.splice(i, 1); } } },
  };
}
