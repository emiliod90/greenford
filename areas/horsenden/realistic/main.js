// Horsenden Hill: start here. land.js is the ground, trees.js the woods, built.js houses and bridges.
import * as THREE from 'three';
import { loadLand, makeGround, makeGrowth, makeWater, X0, Z0, W, D } from './land.js';
import { plant } from './trees.js';
import { makeHouses, makeBridges, makeBoats, makeLandmarks } from './built.js';
const $ = i => document.getElementById(i), go = $('go'), rad = Math.PI / 180, touch = matchMedia('(pointer:coarse)').matches;
let steps = 0; const step = () => go.textContent = `Loading ${Math.min(99, Math.round(++steps / 15 * 100))}%`;
const R = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' }); let ratio = Math.min(devicePixelRatio, touch ? 1.25 : 1.6);
R.setPixelRatio(ratio); R.setSize(innerWidth, innerHeight); R.toneMapping = THREE.ACESFilmicToneMapping; R.toneMappingExposure = 1.12; R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFShadowMap; R.shadowMap.autoUpdate = false; document.body.prepend(R.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(66, innerWidth / innerHeight, .1, 15000); scene.fog = new THREE.FogExp2(new THREE.Color(.50, .63, .76), .000125);

// a sunny afternoon in early summer: sun in the south-west, 43 degrees up
const az = 238 * rad, el = 43 * rad, sun = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)); sun.colour = new THREE.Color(1, .92, .78); sun.power = 4.3;
const sky = new THREE.HemisphereLight(new THREE.Color(.84, .89, 1), new THREE.Color(.34, .33, .20), 1.9); scene.add(sky);
const light = new THREE.DirectionalLight(sun.colour, sun.power); light.castShadow = true; light.shadow.mapSize.setScalar(touch ? 2048 : 4096); light.shadow.bias = -.0004; light.shadow.normalBias = .06; light.shadow.radius = 2.2; light.shadow.intensity = .93; Object.assign(light.shadow.camera, { left: -82, right: 82, top: 82, bottom: -82, near: 10, far: 420 }); scene.add(light, light.target);
const dome = new THREE.Mesh(new THREE.SphereGeometry(12000, 40, 24), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, uniforms: { sun: { value: sun }, t: { value: 0 }, nT: { value: null }, raw: { value: 0 } }, vertexShader: 'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
  fragmentShader: `varying vec3 d; uniform vec3 sun; uniform float t; uniform sampler2D nT; void main(){ vec3 v=normalize(d); float h=max(0.,v.y); vec3 c=mix(vec3(.50,.64,.79),vec3(.055,.165,.47),pow(h,.50)); float s=max(0.,dot(v,sun)); c+=vec3(1.,.85,.6)*(pow(s,900.)*9.+pow(s,14.)*.16+pow(s,3.)*.05);
  if(v.y>.015){ vec2 p=v.xz/(v.y+.28)*.17+t*.0006; float a=texture2D(nT,p*.55).r*.55+texture2D(nT,p*1.3+.2).g*.33+texture2D(nT,p*3.1).b*.13+texture2D(nT,p*.9+.6).r*.12; float k=smoothstep(.60,.86,a)*smoothstep(.015,.16,v.y); float lit=smoothstep(.95,.55,a+texture2D(nT,p*1.3+.2+sun.xz*.02).g*.12); c=mix(c,mix(vec3(.62,.67,.74),vec3(1.12,1.08,1.0),.35+.65*lit),k*.85); }
  gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` })); dome.renderOrder = -1; dome.frustumCulled = false; scene.add(dome);

const L = await loadLand(step); dome.material.uniforms.nT.value = L.U.nT.value;
const only = new THREE.Scene(); only.add(dome); const env = new THREE.PMREMGenerator(R).fromScene(only, 0, 1, 13000).texture; scene.add(dome);
makeGround(L, scene); step(); const house = await makeHouses(L, scene); step(); const site = await (await fetch('data/site.json')).json(), deck = makeBridges(L, scene, site.level); makeBoats(L, scene, site); const posts = makeLandmarks(L, scene); step();
const T = await plant(L, scene, R, sun, sky, house); step(); const growth = makeGrowth(L, scene, T.leafT); makeWater(L, scene, env); step();

// ---------- you ----------
const SPOTS = { 'The top': [1289, -497, 98], 'Wembley view': [1368, -530, 71], 'Harrow view': [1282, -560, 346], 'Oak wood': [1438, -772, 215], 'Ballot Box Bridge': [1359, -43.5, 279], 'Paradise Fields': [497, -344, 138], 'West meadows': [905, -520, 85] };
const me = { x: 0, z: 0, y: 0, vy: 0, yaw: 0, pitch: 0, bob: 0, ground: true }, keys = {}, floor = (x, z, from) => Math.max(L.at(x, z), deck(x, z, from));
function stand(x, z, b, p = -2) { Object.assign(me, { x, z, yaw: -b * rad, pitch: p * rad, vy: 0 }); me.y = floor(x, z, 999); settle(true); }
const shut = (x, z, y) => { if (x < X0 + 30 || x > X0 + W - 30 || z < Z0 + 30 || z > Z0 + D - 30) return true; const onDeck = deck(x, z, y) > -50; if (!onDeck && L.level(x, z) - L.at(x, z) > .45) return true; return house(x, z) || T.hit(x, z, .28) || posts.some(p => Math.hypot(p.x - x, p.z - z) < p.r); };
let sx = 1e9, sz = 0; function settle(force) {
  const fresh = T.refill(me.x, me.z, quality); if (fresh || force || Math.hypot(me.x - sx, me.z - sz) > 4) { sx = me.x; sz = me.z; const y = L.at(sx, sz); light.target.position.set(sx, y, sz); light.position.copy(light.target.position).addScaledVector(sun, 210); light.target.updateMatrixWorld(); R.shadowMap.needsUpdate = true; }
}
const say = (t, ms = 2600) => { const n = $('note'); n.textContent = t; n.hidden = false; clearTimeout(say.t); say.t = setTimeout(() => n.hidden = true, ms); };
const PLACES = [['The top of the hill', 1303, -500, 95], ['Horsenden Wood', 1400, -760, 150], ['Horsenden Farm', 1455, -140, 85], ['Ballot Box Bridge', 1337, -49, 75], ['Paradise Fields', 380, -270, 230], ['Perivale Wood', 1090, 140, 190], ['Sudbury golf course', 1950, -480, 330], ['Horsenden Hill West', 850, -520, 330], ['Horsenden Hill', 1330, -420, 420]];
let eyes = 1.12, quality = 1, playing = false, last = performance.now(), slow = 0, fast = 0, clock = 0;
function move(dt) {
  let f = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0) + stick.y, s = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0) + stick.x; const l = Math.hypot(f, s); if (l > 1) { f /= l; s /= l; }
  const v = (keys.ShiftLeft || keys.ShiftRight || stick.run ? 6.4 : 2.6) * dt, dx = (-Math.sin(me.yaw) * f + Math.cos(me.yaw) * s) * v, dz = (-Math.cos(me.yaw) * f - Math.sin(me.yaw) * s) * v, from = me.y + .4;
  const stuck = shut(me.x, me.z, from); if (dx || dz) { if (stuck || !shut(me.x + dx, me.z + dz, from)) { me.x += dx; me.z += dz; } else if (!shut(me.x + dx, me.z, from)) me.x += dx; else if (!shut(me.x, me.z + dz, from)) me.z += dz; me.bob += Math.hypot(dx, dz) * 2.1; }
  const g = floor(me.x, me.z, from); if (keys.Space && me.ground) { me.vy = 4.1; me.ground = false; } if (!me.ground) { me.vy -= 9.8 * dt; me.y += me.vy * dt; if (me.y <= g) { me.y = g; me.ground = true; me.vy = 0; } } else if (g < me.y - .8) me.ground = false; else me.y += (g - me.y) * Math.min(1, dt * 14);
  settle(false);
}
function draw() {
  L.U.time.value = T.wind.value = clock; const dim = L.land(me.x, me.z, 0); eyes += ((1.12 + dim * .62) - eyes) * (playing ? .03 : 1); R.toneMappingExposure = eyes; const want = keys.KeyZ ? 18 : 66; if (Math.abs(cam.fov - want) > .1) { cam.fov += (want - cam.fov) * .2; cam.updateProjectionMatrix(); } dome.material.uniforms.t.value = clock; cam.position.set(me.x, me.y + 1.68 + Math.sin(me.bob) * .025, me.z); cam.rotation.set(me.pitch, me.yaw, 0, 'YXZ'); dome.position.copy(cam.position); L.U.eye.value.copy(cam.position); R.render(scene, cam);
}
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000), real = now - last; last = now; clock += dt; if (playing) move(dt); draw(); if (clock % .5 < dt) { let n = PLACES.find(p => Math.hypot(me.x - p[1], me.z - p[2]) < p[3]); $('where').innerHTML = `${n ? n[0] : 'Greenford'}<small>${Math.round(L.at(me.x, me.z))} m above the sea</small>`; }
  if (document.hidden || !playing) return; // keep it smooth: draw less when the computer struggles
  if (real > 30) slow++; else if (real < 20) fast++; if (slow + fast > 90) { if (slow > 60 && ratio > .7) { ratio = Math.max(.7, ratio * .85); quality = Math.max(.55, quality * .85); R.setPixelRatio(ratio); growth.forEach(g => g.geometry.instanceCount = g.full * quality | 0); } slow = fast = 0; }
}
// ---------- hands ----------
const stick = { x: 0, y: 0, run: false }, fingers = new Map();
addEventListener('keydown', e => { if (e.target.tagName == 'BUTTON' && (e.code == 'Space' || e.code == 'Enter')) return; keys[e.code] = true; if (/Arrow|Space/.test(e.code)) e.preventDefault(); if (e.repeat || !playing) return; if (e.code == 'KeyM') sound(); if (e.code == 'KeyP') { const s = `${me.x.toFixed(0)},${me.z.toFixed(0)},${((-me.yaw / rad % 360 + 360) % 360).toFixed(0)}`; navigator.clipboard?.writeText(`${location.origin}${location.pathname}?at=${s}`).then(() => say('Link to this spot copied'), () => say(`This spot: ${s}`)); } });
addEventListener('keyup', e => keys[e.code] = false); addEventListener('blur', () => { for (const k in keys) keys[k] = false; });
const look = (x, y, k) => { me.yaw -= x * k; me.pitch = Math.max(-1.45, Math.min(1.45, me.pitch - y * k)); };
R.domElement.addEventListener('click', () => { if (playing && !touch) R.domElement.requestPointerLock?.()?.catch?.(() => {}); }); addEventListener('mousemove', e => { if (document.pointerLockElement) look(e.movementX, e.movementY, .0021); });
R.domElement.addEventListener('pointerdown', e => { if (e.pointerType != 'mouse') fingers.set(e.pointerId, { x: e.clientX, y: e.clientY, px: e.clientX, py: e.clientY, walk: e.clientX < innerWidth * .45 }); });
addEventListener('pointermove', e => { const f = fingers.get(e.pointerId); if (!f) return; if (f.walk) { stick.x = Math.max(-1, Math.min(1, (e.clientX - f.x) / 55)); stick.y = Math.max(-1, Math.min(1, (f.y - e.clientY) / 55)); stick.run = f.y - e.clientY > 95; } else look(e.clientX - f.px, e.clientY - f.py, .0052); f.px = e.clientX; f.py = e.clientY; });
for (const n of ['pointerup', 'pointercancel']) addEventListener(n, e => { if (fingers.get(e.pointerId)?.walk) stick.x = stick.y = 0, stick.run = false; fingers.delete(e.pointerId); });
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); R.setSize(innerWidth, innerHeight); });
// ---------- wind and birds, made by the browser ----------
let ac = null, out; function sound(on) {
  if (!ac) { if (on === false) return; ac = new AudioContext(); out = ac.createGain(); out.gain.value = 0; out.connect(ac.destination); const n = ac.createBuffer(1, ac.sampleRate * 4, ac.sampleRate), d = n.getChannelData(0); let b = 0; for (let i = 0; i < d.length; i++) d[i] = b = b * .985 + (Math.random() * 2 - 1) * .015; const s = ac.createBufferSource(), f = ac.createBiquadFilter(), g = ac.createGain(), o = ac.createOscillator(), og = ac.createGain(); s.buffer = n; s.loop = true; f.type = 'lowpass'; f.frequency.value = 650; g.gain.value = 1.5; o.frequency.value = .09; og.gain.value = .7; o.connect(og).connect(g.gain); s.connect(f).connect(g).connect(out); s.start(); o.start(); chirp(); sound.on = false; }
  sound.on = on ?? !sound.on; ac.resume(); out.gain.linearRampToValueAtTime(sound.on ? .55 : 0, ac.currentTime + .6); if (on === undefined) say(sound.on ? 'Sound on' : 'Sound off');
}
function chirp() { if (sound.on) { const w = L.land(me.x, me.z, 0), t = ac.currentTime + .05, p = ac.createStereoPanner(), g = ac.createGain(), base = 2300 + Math.random() * 2600, n = 2 + Math.random() * 7 | 0, kind = Math.random(); p.pan.value = Math.random() * 1.6 - .8; g.gain.value = .02 + .05 * Math.random() * (.4 + w); g.connect(p).connect(out); for (let i = 0; i < n; i++) { const o = ac.createOscillator(), e = ac.createGain(), a = t + i * (kind < .4 ? .11 : .2), f = base * (kind < .4 ? 1 : 1 + (i % 3) * .13); o.frequency.setValueAtTime(f, a); o.frequency.exponentialRampToValueAtTime(f * (kind < .7 ? 1.35 : .75), a + .08); e.gain.setValueAtTime(0, a); e.gain.linearRampToValueAtTime(1, a + .02); e.gain.exponentialRampToValueAtTime(.001, a + .13); o.connect(e).connect(g); o.start(a); o.stop(a + .15); } } setTimeout(chirp, 500 + Math.random() * 2600); }

for (const [n, s] of Object.entries(SPOTS)) { const b = document.createElement('button'); b.textContent = n; b.onclick = () => { stand(...s); b.blur(); }; $('go-to').append(b); }
const at = new URLSearchParams(location.search).get('at')?.split(',').map(Number); stand(...(at?.length > 2 && at.every(Number.isFinite) ? at : SPOTS['The top'])); 
await R.compileAsync(scene, cam); draw(); go.textContent = 'Walk'; go.disabled = false; requestAnimationFrame(frame);
go.onclick = () => { $('start').hidden = true; $('go-to').hidden = false; playing = true; sound(true); if (!touch) R.domElement.requestPointerLock?.()?.catch?.(() => {}); };
window.hill = { me, stand, draw, R, T, L, SPOTS, cam, shut, floor, keys, play: () => { $('start').hidden = true; $('go-to').hidden = false; playing = true; }, step: dt => { clock += dt; move(dt); } };
