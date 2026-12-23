import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

// Scene space: x = east along the viaduct, y = up, z = south. The model is made in Blender (x, y north, z up).
const $ = id => document.getElementById(id), go = $('go');
const COL = {"white": [0.8, 0.79, 0.75], "navy": [0.035, 0.05, 0.22], "black": [0.02, 0.02, 0.022], "dark": [0.07, 0.075, 0.085], "teal": [0.18, 0.42, 0.42], "steel": [0.42, 0.43, 0.44], "yellow": [0.8, 0.58, 0.1], "line": [0.72, 0.71, 0.68], "yline": [0.72, 0.55, 0.16], "kerb": [0.45, 0.44, 0.42], "shutter": [0.36, 0.37, 0.38], "frameblue": [0.05, 0.09, 0.17], "red": [0.52, 0.03, 0.03], "awnred": [0.5, 0.05, 0.05], "awngreen": [0.06, 0.26, 0.16], "postbox": [0.55, 0.02, 0.02], "wood": [0.24, 0.13, 0.07], "door": [0.05, 0.16, 0.13], "pvc": [0.86, 0.86, 0.85], "binblue": [0.03, 0.12, 0.42], "carblue": [0.02, 0.09, 0.36], "carsilver": [0.5, 0.52, 0.54], "cargrey": [0.1, 0.11, 0.13], "carred": [0.36, 0.02, 0.025], "carwhite": [0.8, 0.8, 0.8], "carblack": [0.015, 0.016, 0.02], "tyre": [0.02, 0.02, 0.02], "rim": [0.48, 0.49, 0.5], "lampw": [0.85, 0.85, 0.82], "lampr": [0.45, 0.01, 0.01], "lampa": [0.8, 0.3, 0.02], "bark": [0.16, 0.12, 0.09], "glassblock": [0.72, 0.78, 0.7], "glassdark": [0.02, 0.025, 0.03], "whitetile": [0.76, 0.76, 0.74], "tactile": [0.5, 0.43, 0.38], "darkgreen": [0.02, 0.085, 0.05], "rust": [0.16, 0.085, 0.05], "skin1": [0.52, 0.33, 0.23], "skin2": [0.22, 0.12, 0.075], "skin3": [0.62, 0.42, 0.31], "cloth1": [0.05, 0.07, 0.13], "cloth2": [0.3, 0.31, 0.33], "cloth3": [0.4, 0.08, 0.08], "cloth4": [0.62, 0.6, 0.55], "cloth5": [0.07, 0.2, 0.14], "cloth6": [0.55, 0.38, 0.1], "denim": [0.07, 0.11, 0.2], "chino": [0.33, 0.27, 0.19], "hair1": [0.025, 0.018, 0.014], "hair2": [0.12, 0.07, 0.035], "paper": [0.7, 0.68, 0.62], "shopwall": [0.55, 0.52, 0.46], "counter": [0.3, 0.18, 0.1], "bagblue": [0.05, 0.14, 0.4], "btgreen": [0.05, 0.13, 0.08], "trainwhite": [0.78, 0.79, 0.8], "trainblue": [0.03, 0.07, 0.3], "glow": [1, 0.93, 0.78], "roofgrey": [0.3, 0.3, 0.31], "render": [0.7, 0.66, 0.58]};
const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: 'high-performance' });
let ratio = Math.min(devicePixelRatio, 1.75);
renderer.setPixelRatio(ratio); renderer.setSize(innerWidth, innerHeight);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 0.98;
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
document.body.prepend(renderer.domElement);
const scene = new THREE.Scene(), cam = new THREE.PerspectiveCamera(68, innerWidth / innerHeight, 0.08, 900);
scene.fog = new THREE.Fog(0xb4c8dd, 45, 760);

// ---------- loading ----------
const files = { sky: 'sky.jpg', light: 'light.jpg', light2: 'light2.jpg' }, got = {};
const bump = () => { const v = Object.values(got), p = v.reduce((s, x) => s + x, 0) / 18; go.textContent = `Loading ${Math.min(99, Math.round(p * 100))}%`; };
const done = () => { got[Math.random()] = 1; bump(); };
const TL = new THREE.TextureLoader(), aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
const tex = (f, srgb, wrap = true) => { const t = TL.load(f, done); t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; if (wrap) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = aniso; return t; };
const later = f => TL.loadAsync(f).then(t => { done(); return t; });

const SURF = ['redbrick', 'brownbrick', 'bluebrick', 'whitebrick', 'buffstone', 'slabs', 'blockpave', 'creamtile', 'rooftile', 'asphalt', 'concrete', 'grass', 'floortile', 'ballast', 'corrug', 'platfloor'];
const BUMP = { asphalt: .7, concrete: .6, grass: 1, creamtile: .5, slabs: .9, floortile: .4, platfloor: .7, ballast: 1.3, corrug: .8 }, ALIAS = { platfloor: 'asphalt' };
const macro = tex('macro.jpg', false), cache = {};
let lightMap = null, lightIn = null, streetEnv = null;

// Blotches, streaks and dirt near the ground, so no surface looks freshly tiled; baked light in place of a flat ambient.
// chewing gum and drips on the paving
const GUM = `
      if(up>.5&&vWP.y<.3){ vec2 q=vWP.xz*3.1, i=floor(q), f=fract(q); vec2 r=fract(sin(vec2(dot(i,vec2(127.1,311.7)),dot(i,vec2(269.5,183.3))))*43758.5); float d=length(f-.2-.6*r); float k=step(.62,fract(r.x*17.3)); diffuseColor.rgb*=1.-k*.38*(1.-smoothstep(.03+.05*r.y,.05+.06*r.y,d)); }`;
// old repairs and oil marks in the tarmac
const ROAD = `
      vec2 rp=vWP.xz+(g1.rg-.5)*.10, cz=vec2(5.3,9.1), ci=floor(rp/cz), cf=rp-ci*cz; float h1=fract(sin(dot(ci,vec2(12.98,78.23)))*43758.5), h2=fract(h1*57.3), h3=fract(h1*191.7);
      vec2 a=vec2(.4+h2*1.8,.5+h3*3.), b=a+vec2(.9+h3*1.9,1.6+h2*4.); vec2 e=min(cf-a,b-cf); float ed=min(e.x,e.y);
      if(h1>.62){ float pin=smoothstep(0.,.015,ed); diffuseColor.rgb*=mix(1.,.80+h2*.10,pin); diffuseColor.rgb*=1.-.45*(1.-smoothstep(0.,.03,abs(ed)))*step(-.03,ed); }
      float oil=smoothstep(.66,.86,texture2D(macroT,vWP.xz*.23).r)*smoothstep(.5,.75,g2.b); diffuseColor.rgb*=1.-oil*.35;`;
// how much open sky reaches a spot: used for people, cars and small things, which have no baked light
const SKY = `
float skyAt(vec3 p){
  if(p.y<6.1&&p.x>-42.2&&p.x<-14.6&&p.z>10.6&&p.z<27.7) return .30;
  if(p.y<12.6&&p.x>-41.6&&p.x<-8.9&&p.z>-3.2&&p.z<=10.6) return .34;
  if(p.y>9.9&&p.y<13.05&&p.x>-8.9&&p.x<81.&&p.z>-5.2&&p.z<7.9) return .50;
  if(p.y<8.&&p.x>-6.&&p.x<7.8&&p.z>-24.&&p.z<11.) return .20;
  if(p.y<3.4&&p.x>-15.&&p.x<-6.4&&p.z>11.&&p.z<33.) return .5;
  if(p.y<3.15&&p.z>13.&&p.z<57.&&p.x>12.2) return .32;
  if(p.y<3.15&&p.z>36.&&p.z<88.&&p.x<-12.75-max(0.,p.z-37.)*.112) return .32;
  return 1.; }`;
function weather(m, kind) {
  m.onBeforeCompile = s => {
    s.uniforms.macroT = { value: macro };
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;varying vec3 vWN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP=(modelMatrix*vec4(position,1.)).xyz;vWN=normalize(mat3(modelMatrix)*normal);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWP;varying vec3 vWN;uniform sampler2D macroT;' + SKY);
    if (kind === 'surface') s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
      float up=step(.7,abs(vWN.y)); vec2 mu=mix(vec2(vWP.x+vWP.z,vWP.y),vWP.xz,up);
      vec3 g1=texture2D(macroT,mu*.071).rgb, g2=texture2D(macroT,mu*.019+.37).rgb;
      float dirt=(g1.b-.5)*.34+(g2.r-.5)*.30+(g1.g-.5)*.16*(1.-up);
      float base=(1.-up)*(1.-smoothstep(.1,1.1+g1.r*.8,vWP.y))*.28;
      diffuseColor.rgb*=1.+(dirt-base)*${/tile|platfloor/.test(m.name) ? '.3' : '1.'};${m.name === 'asphalt' ? ROAD : m.name === 'slabs' ? GUM : ''}`);
    if (m.lightMap) s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', `
      vec3 lm=texture2D(lightMap,vLightMapUv).rgb; lm=lm*lm*2.0; lm=lm*1.45+vec3(.012,.012,.013);
      irradiance+=lm*PI;
      float open=clamp(dot(lm,vec3(.33))*2.4,.05,1.);
      #if defined(USE_ENVMAP) && defined(RE_IndirectSpecular)
        radiance+=getIBLRadiance(geometryViewDir,geometryNormal,material.roughness)*open;
      #endif`);
    else s.fragmentShader = s.fragmentShader.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      float sk=skyAt(vWP);
      #if defined(USE_ENVMAP) && defined(STANDARD)
        iblIrradiance*=sk; radiance*=mix(.35,1.,sk);
      #endif
      irradiance+=vec3(1.,.95,.86)*(1.-sk)*${kind === 'person' ? '.95' : '.75'};
      #ifdef USE_CLEARCOAT
        clearcoatRadiance*=mix(.3,1.,sk);
      #endif`);
  };
  m.customProgramCacheKey = () => kind + (m.name === 'asphalt' ? 'R' : /tile|platfloor/.test(m.name) ? 'C' : m.name === 'slabs' ? 'S' : '') + (m.lightMap ? 'L' : '');
  return m;
}
function material(name, group) {
  const room = group === 'inside', lit = group === 'static' || room, key = name + (room ? '|I' : lit ? '|L' : group === 'far' ? '|F' : group === 'train' ? '|T' : ''); if (cache[key]) return cache[key];
  const o = { name, roughness: .6, metalness: 0 }; let m, kind = 'plain';
  if (SURF.includes(name)) {
    const f = ALIAS[name] || name, n = tex(f + '_n.jpg', false); Object.assign(o, { map: tex(f + '_c.jpg', true), normalMap: n, roughnessMap: tex(f + '_r.jpg', false), roughness: 1, normalScale: new THREE.Vector2(1, -1).multiplyScalar(BUMP[name] ?? 1.15) }); kind = 'surface'; if (name === 'platfloor') o.color = new THREE.Color(.62, .62, .64);
  } else if (name === 'signs2') o.map = tex('signs2.jpg', true, false), o.roughness = .35;
  else if (name === 'gutter') Object.assign(o, { map: tex('gutter.png', true, false), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, roughness: 1 });
  else if (name === 'signs') o.map = tex('signs.jpg', true, false), o.roughness = .42;
  else if (name === 'interior') { const t = tex('interior.jpg', true, false); return cache[key] = new THREE.MeshBasicMaterial({ map: t, color: 0xd8d2c6 }); }
  else if (name === 'glow') return cache[key] = new THREE.MeshBasicMaterial({ color: new THREE.Color(2.6, 2.4, 2.05) });
  else if (name === 'sigg') return cache[key] = new THREE.MeshBasicMaterial({ color: new THREE.Color(.1, 2.2, .8) });
  else if (name === 'leaf') Object.assign(o, { map: tex('leaf.png', true, false), alphaTest: .42, side: THREE.DoubleSide, roughness: .7 });
  else {
    const c = COL[name] || [.5, .5, .5]; o.color = new THREE.Color(...c);
    if (name === 'carglass') Object.assign(o, { color: new THREE.Color(.012, .016, .02), roughness: .04, envMapIntensity: 1.1 });
    else if (name === 'glassd') Object.assign(o, { color: new THREE.Color(.01, .013, .016), roughness: .03, transparent: true, opacity: .36, depthWrite: false });
    else if (name === 'glassshop') Object.assign(o, { color: new THREE.Color(.01, .013, .015), roughness: .02, transparent: true, opacity: .10, depthWrite: false, envMapIntensity: 1.0 });
    else if (name === 'glassdark') Object.assign(o, { roughness: .08 });
    else if (name === 'glassblock') Object.assign(o, { color: new THREE.Color(.55, .62, .56), emissive: new THREE.Color(.72, .80, .72), emissiveIntensity: .55, roughness: .25, side: THREE.DoubleSide });
    else if (name === 'glassc') Object.assign(o, { color: new THREE.Color(.2, .25, .25), roughness: .03, transparent: true, opacity: .18, depthWrite: false, side: THREE.DoubleSide });
    else if (/^car|^red$|postbox/.test(name)) { m = new THREE.MeshPhysicalMaterial({ ...o, roughness: .42, metalness: /silver|grey|blue/.test(name) ? .35 : 0, clearcoat: 1, clearcoatRoughness: .05 }); }
    else if (name === 'steel' || name === 'rim') o.metalness = .55, o.roughness = .42;
    else if (name === 'black' || name === 'navy') o.roughness = .35;
  }
  m ||= new THREE.MeshStandardMaterial(o);
  if (lit) m.lightMap = room ? lightIn : lightMap;
  if (lit || group === 'far' || group === 'train') m.side = THREE.DoubleSide;
  if (name.startsWith('glass')) m.userData.street = 1; if (/^car|^red$/.test(name)) m.userData.street = 1;
  return cache[key] = weather(m, kind);
}

const player = { x: 0, z: 0, y: 1.7, yaw: 0, pitch: 0, bob: 0 };
const SPOTS = { Street: [-7.7, 37.6, -27, 7, 0], 'Ticket hall': [-15.6, 25.7, 84, 3, .125], Platforms: [-7.6, 1.6, -92, 2, 10.1], 'Station front': [6.2, 27, 100, 3, 0], Shops: [4.9, 66, 22, 2, .125] };
let feet = 0;
function spot(k) { const [x, z, yaw, p, f] = SPOTS[k]; feet = f; Object.assign(player, { x, z, yaw: THREE.MathUtils.degToRad(yaw), pitch: THREE.MathUtils.degToRad(p) }); }
spot('Street');

let segs = [], hmap = null, trains = []; const H = { x0: -60, z0: -70, s: 4, w: 520, h: 960 };
function heights(mesh) { // where the pavement is, from the model itself
  const c = document.createElement('canvas'); c.width = H.w; c.height = H.h; const g = c.getContext('2d', { willReadFrequently: true }); g.fillStyle = '#fff';
  mesh.traverse(o => { if (!o.isMesh) return; const p = o.geometry.attributes.position, i = o.geometry.index;
    for (let a = 0; a < i.count; a += 3) { const v = [i.getX(a), i.getX(a + 1), i.getX(a + 2)]; if (!v.every(k => p.getY(k) > .08 && p.getY(k) < .2)) continue;
      g.beginPath(); v.forEach((k, n) => g[n ? 'lineTo' : 'moveTo']((p.getX(k) - H.x0) * H.s, (p.getZ(k) - H.z0) * H.s)); g.fill(); } });
  hmap = g.getImageData(0, 0, H.w, H.h).data;
}
const street = (x, z) => { const i = Math.floor((x - H.x0) * H.s), j = Math.floor((z - H.z0) * H.s); return hmap && i >= 0 && j >= 0 && i < H.w && j < H.h && hmap[(j * H.w + i) * 4 + 3] > 128 ? .125 : 0; };

let floors = [], gates = [], esc = null;
const inside = (x, y, p) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if ((p[i][1] > y) !== (p[j][1] > y) && x < (p[j][0] - p[i][0]) * (y - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
// highest floor within a step's reach, so you can be under the tracks or on the platform above
function ground(x, z, from) { let h = street(x, z);
  for (const f of floors) { if (!inside(x, -z, f.p)) continue; let v = f.z; if (f.r) { const r = f.r; v = r[r.length - 1][1]; for (let i = 0; i < r.length - 1; i++) if (x <= r[i + 1][0]) { v = r[i][1] + (r[i + 1][1] - r[i][1]) * Math.max(0, (x - r[i][0]) / (r[i + 1][0] - r[i][0])); break; } } if (v <= from + .62 && v > h) h = v; }
  return h; }
async function model() { // the Blender model, stored as text so that shared links can load it too
  const res = await fetch('model.json'), rd = res.body.getReader(), parts = []; let n = 0;
  for (;;) { const { done: end, value } = await rd.read(); if (end) break; parts.push(value); n += value.length; got.world = Math.min(5, n / 1350556); bump(); }
  const packed = Uint8Array.from(atob(JSON.parse(await new Blob(parts).text()).glb.join('')), c => c.charCodeAt(0));
  const bin = await new Response(new Blob([packed]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  return new GLTFLoader().parseAsync(bin, '');
}
async function load() {
  const [glb, sky, light, light2, world] = await Promise.all([
    model(),
    later(files.sky), later(files.light), later(files.light2), fetch('world.json').then(r => r.json())]);
  sky.mapping = THREE.EquirectangularReflectionMapping; sky.colorSpace = THREE.SRGBColorSpace;
  scene.background = sky; scene.backgroundIntensity = 1.3; const pm = new THREE.PMREMGenerator(renderer);
  scene.environment = pm.fromEquirectangular(sky).texture; scene.environmentIntensity = 1.0;
  for (const l of [light, light2]) { l.channel = 1; l.flipY = false; l.anisotropy = 4; } lightMap = light; lightIn = light2;

  const sun = new THREE.DirectionalLight(new THREE.Color(1, .93, .82), 5.2), d = new THREE.Vector3(-.342 * .743, .669, .94 * .743).normalize(), mid = new THREE.Vector3(-2, 0, 30);
  sun.position.copy(mid).addScaledVector(d, 170); sun.target.position.copy(mid); sun.castShadow = true; sun.shadow.mapSize.setScalar(Math.min(4096, renderer.capabilities.maxTextureSize));
  Object.assign(sun.shadow.camera, { left: -52, right: 52, top: 62, bottom: -62, near: 20, far: 330 }); sun.shadow.bias = -.00025; sun.shadow.normalBias = .03; scene.add(sun, sun.target);

  const byName = {}; glb.scene.children.slice().forEach(o => byName[o.name] = o);
  for (const [n, o] of Object.entries(byName)) o.traverse(q => { if (q.isMesh) { q.material = material(q.material.name, n); q.castShadow = !/glass|glow|sigg|interior/.test(q.material.name) && n !== 'far'; q.receiveShadow = true; } });
  scene.add(byName.inside, byName.static, byName.far, byName.props); heights(byName.static);
  byName.far.traverse(q => { if (q.isMesh) q.castShadow = true; });
  // trees: a detailed one close by, a light one further away
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0), near = ([x, y]) => Math.hypot(x, y + 25) < 88;
  for (const [n, list] of [['tree', world.trees.filter(t => !near(t))], ['tree2', world.trees.filter(near)]]) byName[n].traverse(q => { if (!q.isMesh) return;
    if (q.material.name === 'leaf') { const p = q.geometry.attributes.position, m = q.geometry.attributes.normal, v = new THREE.Vector3(); q.geometry.computeBoundingBox(); const c = q.geometry.boundingBox.getCenter(new THREE.Vector3()); c.y -= 1; for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).sub(c).normalize(); m.setXYZ(i, v.x, v.y, v.z); } }
    const I = new THREE.InstancedMesh(q.geometry, q.material, list.length); list.forEach(([x, y, s, r], i) => I.setMatrixAt(i, M.compose(new THREE.Vector3(x, 0, -y), Q.setFromAxisAngle(Y, r), new THREE.Vector3(s, s, s)))); I.castShadow = I.receiveShadow = true; I.frustumCulled = false; scene.add(I); });
  trains = [[byName.train, -5.95, 1, 0], [byName.train.clone(), 8.75, -1, 31]].map(([o, z, dir, off]) => { o.position.set(400, 9.32, z); scene.add(o); return { o, dir, off }; });
  for (const c of world.coll) { const open = !Array.isArray(c), p = open ? c.p : c, [lo, hi] = open ? c.z : [-1, 8]; for (let i = 0; i < p.length - (open ? 1 : 0); i++) { const a = p[i], b = p[(i + 1) % p.length]; segs.push([a[0], -a[1], b[0], -b[1], lo, hi]); } }
  floors = world.floors; gates = world.gates.map(([x, y, w]) => flaps(x, -y, w)); esc = world.esc; escalator(); crowd(byName);
  await new Promise(r => { const t = setInterval(() => { if (!pending) { clearInterval(t); r(); } }, 60); });
  renderer.shadowMap.needsUpdate = true; renderer.render(scene, cam);
  // what the shop windows and cars reflect: the street itself
  const rt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType, generateMipmaps: true }), cc = new THREE.CubeCamera(.3, 500, rt); cc.position.set(1.5, 2.2, 33); scene.add(cc);
  const tm = renderer.toneMapping; renderer.toneMapping = THREE.NoToneMapping; cc.update(renderer, scene); renderer.toneMapping = tm; streetEnv = pm.fromCubemap(rt.texture).texture;
  for (const m of Object.values(cache)) if (m.userData.street) { m.envMap = streetEnv; m.needsUpdate = true; }
  go.disabled = false; go.textContent = 'Walk around'; ready = true;
}
let pending = true, ready = false; THREE.DefaultLoadingManager.onLoad = () => pending = false; THREE.DefaultLoadingManager.onStart = () => pending = true;
load().catch(e => { console.error(e); go.textContent = 'This could not load. Refresh to try again.'; });

// ---------- moving things ----------
const plain = (c, o = {}) => weather(new THREE.MeshStandardMaterial({ color: new THREE.Color(...c), roughness: .5, ...o }), 'plain');
function flaps(x, z, w) { const m = plain([.36, .03, .025], { roughness: .3 }), g = new THREE.BoxGeometry(w / 2 - .02, .72, .03); g.translate(w / 4 - .01, .62, 0); const a = new THREE.Mesh(g, m), b = new THREE.Mesh(g, m); a.position.set(x, .125, z); b.position.set(x + w, .125, z); b.rotation.y = Math.PI; scene.add(a, b); return { a, b, x: x + w / 2, z, open: 0 }; }
let steps = null;
function escalator() { const n = Math.round((esc.x1 - esc.x0) / .38), g = new THREE.BoxGeometry(.385, .24, esc.y1 - esc.y0 - .03); steps = new THREE.InstancedMesh(g, plain([.16, .165, .17], { metalness: .5, roughness: .45 }), n + 1); steps.frustumCulled = false; steps.receiveShadow = true; scene.add(steps); }
const PAL = { skin: [[.52, .33, .23], [.20, .11, .07], [.62, .42, .31], [.35, .20, .12], [.43, .27, .17]], hair: [[.02, .016, .013], [.10, .06, .03], [.30, .27, .24], [.03, .02, .015]], top: [[.05, .07, .14], [.32, .33, .35], [.36, .06, .06], [.60, .58, .53], [.06, .18, .12], [.50, .34, .08], [.03, .03, .035], [.20, .28, .40]], leg: [[.07, .11, .20], [.03, .03, .035], [.33, .27, .19], [.16, .17, .19]] };
const people = [];
function crowd(by) {
  const tint = (part, c) => { const g = []; by['man_' + part].traverse(q => { if (!q.isMesh) return; const e = q.geometry.clone(); for (const k of Object.keys(e.attributes)) if (!/position|normal/.test(k)) e.deleteAttribute(k); const n = e.attributes.position.count, a = new Float32Array(n * 3), v = c[q.material.name] || COL[q.material.name] || [.3, .13, .11]; for (let i = 0; i < n; i++) a.set(v, i * 3); e.setAttribute('color', new THREE.BufferAttribute(a, 3)); g.push(e); }); return merge(g); };
  const mat = weather(new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .82 }), 'person');
  const hall = [[-9.8, -28.4], [-13.8, -25.7], [-20, -24.4], [-28.6, -22], [-34.6, -18.6], [-36.68, -15.2], [-36.68, -11.2], [-36.6, -8.2], [-33, -2.6], [-30.4, -.75], [-29.6, -.75], [-11, -.75], [-8.4, -1], [-3, -3.4], [1, -4.6]], back = hall.map(([x, y]) => [x + (x < -33 && x > -37 ? -2.34 : 0), y + (y > -1.2 && x < -10 && x > -31 ? -.9 : .35)]);
  const W = [[-11, -38.5], [-12.7, -54], [-14.6, -70], [-16.2, -84]], E = [[8.0, -14.5], [7.9, -34], [7.7, -55]], N = [[-5.1, -9], [-5.0, 10], [-5.8, 23], [-7.2, 40]];
  const list = [[W, 0], [W, .45, .7], [W, .8, -.5], [E, .1], [E, .6, .5], [E, .85, -.4], [hall, 0], [hall, .42], [back, .7], [back, .25], [N, .3], [[[7.2, -61.2]], 0, 0, Math.PI], [[[7.0, -59.9]], 0, 0, 2.6], [[[9.5, -5.9]], 0, 0, -1.5], [[[13.6, -5.4]], 0, 0, -1.9], [[[21, 2.6]], 0, 0, 1.4], [[[31.5, 2.9]], 0, 0, 1.8], [[[-31.9, -19.7]], 0, 0, 1.05], [[[42, -4.3]], 0, 0, -1.6]];
  list.forEach(([path, t0, side = 0, face], i) => {
    const pick = (a, k) => a[(i * k + (i >> 2)) % a.length], c = { P_skin: pick(PAL.skin, 1), P_hair: pick(PAL.hair, 3), P_top: pick(PAL.top, 3), P_leg: pick(PAL.leg, 1), P_shoe: i % 3 ? [.02, .02, .022] : [.6, .6, .58], skinlip: pick(PAL.skin, 1).map((v, k) => v * (k ? .55 : .85)) };
    const add = (part, parent, x, y, z) => { const m = new THREE.Mesh(tint(part, c), mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent.add(m); return m; };
    const root = new THREE.Group(), body = new THREE.Group(); root.add(body); add('torso', body, 0, 0, 0); if (i % 3 === 1) add('pack', body, 0, 0, 0); const P = { root, body, thigh: [], shin: [], up: [], fore: [] };
    for (const s of [-1, 1]) { const t = add('thigh', body, 0, .9, -s * .088), k = add('shin', t, 0, -.43, 0), u = add('upper', body, 0, 1.375, -s * .20), f = add('fore', u, 0, -.27, 0); P.thigh.push(t); P.shin.push(k); P.up.push(u); P.fore.push(f); u.rotation.x = s * .10; }
    const h = .93 + (i * 37 % 13) / 100; root.scale.set(h, h, h * (i % 4 === 2 ? .92 : 1)); scene.add(root);
    let len = 0; const cum = [0]; for (let j = 1; j < path.length; j++) cum.push(len += Math.hypot(path[j][0] - path[j - 1][0], path[j][1] - path[j - 1][1]));
    Object.assign(P, { path, cum, len, d: t0 * len, dir: i % 2 ? 1 : -1, side, v: 1.15 + (i * 53 % 40) / 100, ph: i, wait: 0, feet: path[0][0] < -8 || path.length > 1 ? 0 : 10.1, face, yaw: face ?? 0, fresh: true }); if (path.length === 1 && path[0][1] < -15) P.feet = .125; people.push(P);
  });
}
function merge(g) { const n = g.reduce((s, e) => s + (e.index ? e.index.count : e.attributes.position.count), 0), out = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'color']) { const a = new Float32Array(n * 3); let o = 0; for (const e of g) { const t = e.index ? e.toNonIndexed() : e; a.set(t.attributes[k].array, o); o += t.attributes[k].array.length; } out.setAttribute(k, new THREE.BufferAttribute(a, 3)); } return out; }
function walkers(dt) {
  for (const P of people) {
    let sw = 0, x, y;
    if (P.len) {
      if (P.wait > 0) P.wait -= dt; else { P.d += P.dir * P.v * dt; if (P.d > P.len || P.d < 0) { P.d = Math.max(0, Math.min(P.len, P.d)); P.dir *= -1; P.wait = 1.5 + (P.ph * 7 % 9); } else sw = 1; }
      let j = 1; while (j < P.cum.length - 1 && P.cum[j] < P.d) j++; const a = P.path[j - 1], b = P.path[j], t = (P.d - P.cum[j - 1]) / (P.cum[j] - P.cum[j - 1]), dx = (b[0] - a[0]) * P.dir, dy = (b[1] - a[1]) * P.dir, l = Math.hypot(dx, dy); x = a[0] + (b[0] - a[0]) * t - dy / l * P.side; y = a[1] + (b[1] - a[1]) * t + dx / l * P.side;
      const to = Math.atan2(dy, dx); let e = to - P.yaw; e = Math.atan2(Math.sin(e), Math.cos(e)); P.yaw += P.fresh ? e : e * Math.min(1, dt * 5);
      if (P.fresh) P.feet = x > -11.2 && x < 2 && y > -6 ? 10.1 : x < -11.2 && x > -29.5 && y > -4 ? 2 + (x + 27) * .54 : .125;
    } else { [x, y] = P.path[0]; }
    const g = ground(x, -y, P.feet + (P.fresh ? 1.5 : 0)); P.feet += (g - P.feet) * (P.fresh ? 1 : Math.min(1, dt * 12)); P.fresh = false;
    P.amp = (P.amp ?? sw) + (sw - (P.amp ?? sw)) * Math.min(1, dt * 6); if (sw) P.ph += dt * P.v * 4.6; const A = P.amp, idle = Math.sin(performance.now() / 900 + P.ph) * .012 * (1 - A);
    P.root.position.set(x, P.feet + Math.abs(Math.cos(P.ph)) * .022 * A - .012 * A, -y); P.root.rotation.y = P.yaw; P.body.rotation.y = Math.sin(P.ph) * .06 * A + idle; P.body.rotation.z = -.03 * A;
    for (const s of [0, 1]) { const f = P.ph + s * Math.PI; P.thigh[s].rotation.z = Math.sin(f) * .46 * A + .03; P.shin[s].rotation.z = -(.06 + A * (.10 + .78 * Math.max(0, Math.cos(f)) ** 1.4)); P.up[s].rotation.z = -Math.sin(f) * .40 * A + .03; P.fore[s].rotation.z = .16 + A * (.18 + .16 * Math.max(0, -Math.sin(f))); }
  }
}
function trainsAt(t) { let moving = false;
  for (const T of trains) { const u = (t + T.off) % 62, stop = 33; let x = 999; if (u < 13) { const k = 1 - u / 13; x = stop - 235 * k * k * T.dir; } else if (u < 27) x = stop; else if (u < 42) { const k = (u - 27) / 15; x = stop + 250 * k * k * T.dir; }
    T.o.visible = x < 900; if (T.o.visible) { T.o.position.x = x; if (x !== stop) moving = true; } } return moving; }
const X4 = new THREE.Matrix4(); let clock = 0;
function animate(dt) {
  clock += dt; trainsAt(clock); walkers(dt);
  const n = steps.count, run = esc.x1 - esc.x0, off = (clock * .55 / .38) % 1; for (let i = 0; i < n; i++) { const x = esc.x0 + (i + off) * run / (n - 1) - run / (n - 1), k = Math.max(0, Math.min(1, (x - esc.x0) / run)); steps.setMatrixAt(i, X4.makeTranslation(Math.max(esc.x0 - .1, Math.min(esc.x1 + .1, x)), esc.z0 + (esc.z1 - esc.z0) * k - .115, -(esc.y0 + esc.y1) / 2)); } steps.instanceMatrix.needsUpdate = true;
  for (const g of gates) { let d = feet < 3 ? Math.hypot(player.x - g.x, player.z - g.z) : 9; for (const P of people) if (P.len && P.feet < 3) d = Math.min(d, Math.hypot(P.root.position.x - g.x, P.root.position.z - g.z)); g.open += ((d < 1.7 ? 1 : 0) - g.open) * Math.min(1, dt * 9); g.a.rotation.y = g.open * 1.5; g.b.rotation.y = Math.PI - g.open * 1.5; }
}

// ---------- walking ----------
const keys = {}, el = renderer.domElement; let playing = false;
const begin = () => { if (!ready) return; playing = true; $('start').hidden = true; $('jump').hidden = false; el.requestPointerLock?.()?.catch?.(() => {}); };
go.onclick = begin;
for (const k of Object.keys(SPOTS)) { const b = document.createElement('button'); b.textContent = k; b.onclick = () => { spot(k); b.blur(); }; $('jump').append(b); }
addEventListener('keydown', e => { keys[e.code] = 1; if (playing && /Arrow|Space/.test(e.code)) e.preventDefault(); const n = +e.key; if (playing && n >= 1 && n <= 5) spot(Object.keys(SPOTS)[n - 1]); });
addEventListener('keyup', e => keys[e.code] = 0); addEventListener('blur', () => { for (const k in keys) keys[k] = 0; });
const look = (dx, dy, k) => { player.yaw -= dx * k; player.pitch = Math.max(-1.45, Math.min(1.45, player.pitch - dy * k)); };
el.addEventListener('mousemove', e => { if (playing && (document.pointerLockElement === el || e.buttons)) look(e.movementX, e.movementY, .0022); });
el.addEventListener('mousedown', () => { if (playing && document.pointerLockElement !== el) el.requestPointerLock?.()?.catch?.(() => {}); });
const T = {}; let stick = [0, 0];
el.addEventListener('touchstart', e => { for (const t of e.changedTouches) T[t.identifier] = { x: t.clientX, y: t.clientY, sx: t.clientX, sy: t.clientY, move: t.clientX < innerWidth * .45 }; }, { passive: true });
el.addEventListener('touchmove', e => { e.preventDefault(); if (!playing) return; for (const t of e.changedTouches) { const o = T[t.identifier]; if (!o) continue; if (o.move) stick = [Math.max(-1, Math.min(1, (t.clientX - o.sx) / 55)), Math.max(-1, Math.min(1, (t.clientY - o.sy) / 55))]; else look(t.clientX - o.x, t.clientY - o.y, .005); o.x = t.clientX; o.y = t.clientY; } }, { passive: false });
for (const n of ['touchend', 'touchcancel']) el.addEventListener(n, e => { for (const t of e.changedTouches) { if (T[t.identifier]?.move) stick = [0, 0]; delete T[t.identifier]; } });
function push() { const R = .34;
  for (let k = 0; k < 2; k++) for (const [ax, az, bx, bz, lo, hi] of segs) { if (feet < lo || feet > hi) continue; const dx = bx - ax, dz = bz - az, l = dx * dx + dz * dz; let t = l ? ((player.x - ax) * dx + (player.z - az) * dz) / l : 0; t = t < 0 ? 0 : t > 1 ? 1 : t; const ex = player.x - ax - dx * t, ez = player.z - az - dz * t, q = ex * ex + ez * ez; if (q < R * R && q > 1e-9) { const m = Math.sqrt(q); player.x += ex / m * (R - m); player.z += ez / m * (R - m); } }
  player.x = Math.max(-60, Math.min(127, player.x)); player.z = Math.max(-140, Math.min(185, player.z)); }
function step(dt) {
  const f = (keys.KeyW || keys.ArrowUp ? 1 : 0) - (keys.KeyS || keys.ArrowDown ? 1 : 0) - stick[1], r = (keys.KeyD || keys.ArrowRight ? 1 : 0) - (keys.KeyA || keys.ArrowLeft ? 1 : 0) + stick[0], n = Math.max(1, Math.hypot(f, r)), v = (keys.ShiftLeft || keys.ShiftRight ? 7.5 : 3.1) * dt / n;
  const sx = (-Math.sin(player.yaw) * f + Math.cos(player.yaw) * r) * v, sz = (-Math.cos(player.yaw) * f - Math.sin(player.yaw) * r) * v, k = Math.ceil(Math.hypot(sx, sz) / .15) || 1;
  for (let i = 0; i < k; i++) { player.x += sx / k; player.z += sz / k; push(); }
  if (f || r) player.bob += dt * (keys.ShiftLeft ? 13 : 8.5);
  if (esc && player.x > esc.x0 && player.x < esc.x1 && -player.z > esc.y0 - .1 && -player.z < esc.y1 + .1 && feet > .2) player.x += .55 * dt;
  feet += (ground(player.x, player.z, feet) - feet) * Math.min(1, dt * 14); player.y = feet + 1.68 + Math.sin(player.bob) * .018;
}
const place = (x, z) => feet > 9 ? 'Platforms' : feet > .6 ? 'Up to the platforms' : x < -14.4 && z > 10.6 && z < 27.8 ? 'Ticket hall' : x < -9 && z < 10.6 && z > -4 ? 'Under the tracks' : z < -24 ? 'North of the bridge' : z < 11 ? 'Under the railway bridge' : z < 36 ? 'Greenford Station' : z < 90 ? 'Oldfield Lane North' : 'Oldfield Lane North, the houses';
let last = performance.now(), slow = 0, tick = 0, fancy = true, where = '';
function frame(now) {
  requestAnimationFrame(frame); const dt = Math.min(.05, (now - last) / 1000), raw = now - last; last = now; if (!ready) return;
  if (playing) { step(dt); const w = place(player.x, player.z); if (w !== where) $('where').textContent = where = w; } else if (!reduce) player.yaw += Math.sin(now / 5200) * .00012;
  draw(dt);
  if (playing && raw > 34 && raw < 400) { if (++slow > 70) { slow = 0; if (ratio > 1) setRatio(Math.max(1, ratio * .8)); else if (fancy) fancy = false; else if (ratio > .65) setRatio(ratio * .85); } } else slow = Math.max(0, slow - .5);
}
const reduce = matchMedia('(prefers-reduced-motion:reduce)').matches;
// soft glow round bright things, then a light film grade
const rtc = new THREE.WebGLRenderTarget(innerWidth, innerHeight, { type: THREE.HalfFloatType, samples: 4 }), composer = new EffectComposer(renderer, rtc);
composer.setPixelRatio(ratio); composer.setSize(innerWidth, innerHeight); composer.addPass(new RenderPass(scene, cam)); composer.addPass(new UnrealBloomPass(new THREE.Vector2(innerWidth / 2, innerHeight / 2), .16, .55, 1.05)); composer.addPass(new OutputPass());
const grade = new ShaderPass({ uniforms: { tDiffuse: { value: null }, t: { value: 0 } }, vertexShader: 'varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: `varying vec2 u;uniform sampler2D tDiffuse;uniform float t;
  void main(){ vec3 c=texture2D(tDiffuse,u).rgb; float l=dot(c,vec3(.3,.6,.1)); c=mix(vec3(l),c,.90); c+=(vec3(.012,.006,-.010))*smoothstep(.3,.9,l)+vec3(-.004,.002,.010)*(1.-smoothstep(0.,.35,l)); c=mix(c,c*c*(3.-2.*c),.14);
  vec2 d=u-.5; c*=1.-dot(d,d)*.34; c+=(fract(sin(dot(gl_FragCoord.xy+t,vec2(12.9898,78.233)))*43758.5453)-.5)*.022; gl_FragColor=vec4(c,1.); }` }); composer.addPass(grade);
const setRatio = r => { ratio = r; renderer.setPixelRatio(r); composer.setPixelRatio(r); };
let eye = .98;
function draw(dt) {
  const x = player.x, z = player.z, want = feet > 9 ? 1.38 : x < -14.4 && z > 10.6 && z < 27.8 ? 1.25 : x < -9 && x > -42 && z <= 10.6 && z > -4 ? 1.3 : z < 9 && z > -23 ? 1.75 : z <= -23 ? 1.15 : .98; eye += (want - eye) * (dt ? Math.min(1, dt * 1.6) : 1); renderer.toneMappingExposure = eye; // eyes adjusting to indoors
  animate(dt); if (++tick % (fancy ? 2 : 5) === 0 || !dt) renderer.shadowMap.needsUpdate = true;
  cam.position.set(x, player.y, z); cam.rotation.set(player.pitch, player.yaw, 0, 'YXZ'); grade.uniforms.t.value = tick % 61; if (fancy) composer.render(); else renderer.render(scene, cam);
}
requestAnimationFrame(frame);
addEventListener('resize', () => { cam.aspect = innerWidth / innerHeight; cam.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight); });
if (location.hostname === 'localhost') Object.assign(window, { __t: { player, draw, spot, renderer, scene, cam, SPOTS, train: v => clock = v, feet: v => v === undefined ? feet : (feet = v), info: () => renderer.info, ready: () => ready, step, keys, segs } });
