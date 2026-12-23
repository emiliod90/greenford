// Starts the game: light, sky, loop, on-screen text.
import * as THREE from 'three';
import { makeWorld, AREAS } from './world.js';
import { makePlayer } from './player.js';
const $ = id => document.getElementById(id), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, .2, 1400);
const gl = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); gl.setPixelRatio(Math.min(devicePixelRatio, 1.5)); gl.setSize(innerWidth, innerHeight); gl.shadowMap.enabled = true; gl.toneMapping = THREE.ACESFilmicToneMapping; document.body.prepend(gl.domElement);
addEventListener('resize', () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); gl.setSize(innerWidth, innerHeight); });
const sky = scene.background = new THREE.Color('#a9cbe8'); scene.fog = new THREE.Fog(sky, 60, 900); scene.fog.color = sky;
const hemi = new THREE.HemisphereLight('#dcecff', '#8a8060', 1.7), sun = new THREE.DirectionalLight('#fff1d6', 2.6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048); Object.assign(sun.shadow.camera, { left: -70, right: 70, top: 70, bottom: -70, near: 1, far: 300 }); sun.shadow.bias = -.0006; sun.shadow.normalBias = .06; scene.add(hemi, sun, sun.target);

const world = await makeWorld(scene), player = makePlayer(scene, camera, gl.domElement, world);
const jump = async id => { const s = world.areas[id].start; player.put(s.x, s.z, s.facing); await world.near(s.x, s.z); player.put(s.x, s.z, s.facing); };
const q = new URLSearchParams(location.search), at = q.get('at')?.split(',').map(Number); // ?at=x,z,facing opens on a spot
if (at) { player.put(...at); await world.near(at[0], at[1]); player.put(...at); } else await jump(AREAS.includes(q.get('area')) ? q.get('area') : 'greenford');
$('msg').textContent = 'Click to walk'; $('start').onclick = () => gl.domElement.requestPointerLock(); gl.domElement.onclick = () => gl.domElement.requestPointerLock();
document.addEventListener('pointerlockchange', () => $('start').style.display = document.pointerLockElement ? 'none' : 'grid');
let noteEnd = 0; const note = t => { $('note').textContent = t; noteEnd = performance.now() + 4000; };
addEventListener('keydown', e => {
  if (e.metaKey || e.ctrlKey || e.repeat) return; const n = +e.key; if (n >= 1 && n <= AREAS.length) jump(AREAS[n - 1]);
  if (e.code == 'KeyP') { const s = `${world.at(player.pos.x, player.pos.z)?.id ?? 'outside'} at ${player.pos.x.toFixed(1)}, ${player.pos.z.toFixed(1)} facing ${Math.round(player.facing)}`; navigator.clipboard?.writeText(s); note('Copied: ' + s + '. Paste it to Claude.'); }
});
const want = new THREE.Color(), clock = new THREE.Timer(); let time = 0, tick = 0, fps = 60, line = '';
gl.setAnimationLoop(() => {
  clock.update(); const real = clock.getDelta(), dt = Math.min(real, .05); time += dt; fps += (1 / Math.max(real, .001) - fps) * .05;
  player.update(dt); world.update(dt, time, player.pos);
  const here = world.at(player.pos.x, player.pos.z), mood = here?.mood;
  if (mood) { const k = Math.min(1, dt * 1.5); sky.lerp(want.set(mood.sky), k); sun.color.lerp(want.set(mood.sun), k); sun.intensity += (mood.sunStrength - sun.intensity) * k; scene.fog.far += (mood.haze - scene.fog.far) * k; }
  sun.target.position.copy(player.pos); sun.position.copy(player.pos).add({ x: 70, y: 120, z: 60 });
  if (tick++ % 20 == 0) { world.near(player.pos.x, player.pos.z); const t = (here?.name ?? 'Beyond the map') + (here ? ' · ' + (here.owner == 'emiliod90' ? "Emilio's area" : "Pascal's area") : ''); if (t != line) { const [a, b = ''] = (line = t).split(' · '); $('where').replaceChildren(a, Object.assign(document.createElement('small'), { textContent: b })); } if (performance.now() > noteEnd) $('note').textContent = player.flying ? 'Flying: Space up, C down, F to land' : ''; }
  gl.render(scene, camera);
});
window.game = { player, world, get stats() { return { fps: Math.round(fps), drawCalls: gl.info.render.calls, triangles: gl.info.render.triangles, geometries: gl.info.memory.geometries, memoryMB: Math.round((performance.memory?.usedJSHeapSize ?? 0) / 1e6), at: player.pos.toArray().map(v => +v.toFixed(2)), areas: Object.fromEntries(Object.values(world.areas).map(a => [a.id, a.state])) }; } }; // for tests
