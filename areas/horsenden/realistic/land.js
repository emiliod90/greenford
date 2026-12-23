// The ground: heights, paths, grass, flowers and water. Everything is in metres from Greenford Station: x east, y up, z south.
import * as THREE from 'three';
export const X0 = 18, Z0 = -1722, W = 2600, D = 2400, CELL = 4, NX = 651, NZ = 601, FAR = { x: -3882, z: -6122, s: 50, n: 220 };
const raw = async f => new Response((await fetch('data/' + f)).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
export const unzip = raw;
async function grey(f) {
  const b = await createImageBitmap(await (await fetch(`data/${f}.webp`)).blob()), c = document.createElement('canvas'); c.width = b.width; c.height = b.height;
  const g = c.getContext('2d', { willReadFrequently: true }); g.drawImage(b, 0, 0); return { w: b.width, h: b.height, d: g.getImageData(0, 0, b.width, b.height).data };
}
function weave(a) { const { w, h } = a[0], o = new Uint8Array(w * h * 4); for (let c = 0; c < 4; c++) { const s = a[c]?.d; for (let i = c, j = 0; i < o.length; i += 4, j += 4) o[i] = s ? s[j] : 255; } return { w, h, d: o }; }
const pic = ({ w, h, d }) => { const t = new THREE.DataTexture(d, w, h); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 8; t.needsUpdate = true; return t; };

// one tiling noise picture: R large blotches, G middle, B fine, A finest grain
function noise() {
  const N = 256, o = new Uint8Array(N * N * 4); let s = 3; const r = () => (s = s * 16807 % 2147483647) / 2147483647;
  [[4, 4], [16, 3], [48, 2], [128, 1]].forEach(([f0, oct], c) => {
    const v = new Float32Array(N * N); let amp = 1;
    for (let k = 0; k < oct; k++, amp *= .5) { const f = Math.min(128, f0 << k), g = Array.from({ length: f * f }, r); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const u = x * f / N, w = y * f / N, i = u | 0, j = w | 0, a = u - i, b = w - j, p = a * a * (3 - 2 * a), q = b * b * (3 - 2 * b), G = (m, n) => g[(n % f) * f + m % f]; v[y * N + x] += amp * ((G(i, j) * (1 - p) + G(i + 1, j) * p) * (1 - q) + (G(i, j + 1) * (1 - p) + G(i + 1, j + 1) * p) * q); } }
    let lo = 9, hi = -9; for (const x of v) { lo = Math.min(lo, x); hi = Math.max(hi, x); } for (let i = 0; i < v.length; i++) o[i * 4 + c] = 255 * (v[i] - lo) / (hi - lo);
  });
  const t = pic({ w: N, h: N, d: o }); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}

export async function loadLand(step) {
  const [gz, wz, fz, path, road, hard, wet, floor, short, light] = await Promise.all([raw('ground.gz'), raw('water.gz'), raw('far.gz'), ...['path', 'road', 'hard', 'wet', 'floor', 'short', 'light'].map(grey)].map(p => p.then(v => (step(), v))));
  const q = new Int16Array(gz), h = new Float32Array(NX * NZ); for (let j = 0; j < NZ; j++) for (let i = 0, a = 0; i < NX; i++) { a += q[j * NX + i]; h[j * NX + i] = 10 + a / 100; }
  const wq = new Int16Array(wz), fq = new Int16Array(fz), ways = weave([path, road, hard, wet]), land = weave([floor, short, light]);
  const hT = new THREE.DataTexture(h, NX, NZ, THREE.RedFormat, THREE.FloatType); hT.needsUpdate = true;
  const far = (x, z) => { const u = Math.max(0, Math.min(FAR.n - 1.01, (x - FAR.x) / FAR.s - .5)), v = Math.max(0, Math.min(FAR.n - 1.01, (z - FAR.z) / FAR.s - .5)), i = u | 0, j = v | 0, a = u - i, b = v - j, G = (m, n) => fq[n * FAR.n + m] / 10; return (G(i, j) * (1 - a) + G(i + 1, j) * a) * (1 - b) + (G(i, j + 1) * (1 - a) + G(i + 1, j + 1) * a) * b; };
  const inside = (x, z) => x >= X0 && x < X0 + W && z >= Z0 && z < Z0 + D;
  const ways0 = (x, z) => { const u = Math.max(0, Math.min(W - 1.01, x - X0 - .5)), v = Math.max(0, Math.min(D - 1.01, z - Z0 - .5)), i = u | 0, j = v | 0, a = u - i, b = v - j, G = (m, n) => ways.d[(n * W + m) * 4 + 3] / 255; return (G(i, j) * (1 - a) + G(i + 1, j) * a) * (1 - b) + (G(i, j + 1) * (1 - a) + G(i + 1, j + 1) * a) * b; };
  function at(x, z) { const y = bank(x, z), w = inside(x, z) ? ways0(x, z) : 0; if (w < .02) return y; const l = level(x, z); return l < 0 ? y : y + (l - 1.2 - y) * Math.min(1, w * 1.15); }
  function bank(x, z) { // the same two triangles per cell as the mesh and the grass shader
    if (!inside(x, z)) return far(x, z);
    const u = (x - X0) / CELL, v = (z - Z0) / CELL, i = Math.min(NX - 2, u | 0), j = Math.min(NZ - 2, v | 0), f = u - i, g = v - j, k = j * NX + i, a = h[k], b = h[k + 1], c = h[k + NX], d = h[k + NX + 1];
    return f + g < 1 ? a + (b - a) * f + (c - a) * g : d + (c - d) * (1 - f) + (b - d) * (1 - g);
  }
  const read = (P, k) => (x, z, c) => { const i = Math.floor((x - X0) / k), j = Math.floor((z - Z0) / k); return i < 0 || j < 0 || i >= P.w || j >= P.h ? 0 : P.d[(j * P.w + i) * 4 + c] / 255; };
  const level = (x, z) => { const i = Math.round((x - X0) / CELL), j = Math.round((z - Z0) / CELL); if (i < 0 || j < 0 || i >= NX || j >= NZ) return -99; const v = wq[j * NX + i]; return v < 0 ? -99 : 10 + v / 100; };
  const U = { hT: { value: hT }, wayT: { value: pic(ways) }, landT: { value: pic(land) }, nT: { value: noise() }, eye: { value: new THREE.Vector3() }, time: { value: 0 } };
  return { h, wq, at, wet: ways0, far, level, inside, way: read(ways, 1), land: read(land, 2), U };
}

// ---------- shared by the ground and everything that grows on it ----------
export const GLSL = `
uniform highp sampler2D hT; uniform sampler2D wayT, landT, nT; uniform vec3 eye; uniform float time;
const vec2 O=vec2(${X0}.,${Z0}.), SZ=vec2(${W}.,${D}.);
float gh(vec2 p){ vec2 q=clamp((p-O)/${CELL}.,vec2(0.),vec2(${NX - 1}.-.01,${NZ - 1}.-.01)); ivec2 i=ivec2(q); vec2 f=q-vec2(i);
  float a=texelFetch(hT,i,0).r,b=texelFetch(hT,i+ivec2(1,0),0).r,c=texelFetch(hT,i+ivec2(0,1),0).r,d=texelFetch(hT,i+ivec2(1,1),0).r;
  return f.x+f.y<1.?a+(b-a)*f.x+(c-a)*f.y:d+(c-d)*(1.-f.x)+(b-d)*(1.-f.y); }
vec3 turf(vec2 p,float cut){ float a=textureLod(nT,p*.0031,0.).r,b=textureLod(nT,p*.017,0.).r,c=textureLod(nT,p*.083,0.).g; float dry=clamp((a*.55+b*.5+c*.25-.52)*2.3,0.,1.)*(1.-cut*.85);
  vec3 lush=mix(vec3(.066,.096,.024),vec3(.112,.134,.040),c); return mix(mix(lush,vec3(.112,.150,.036),cut),vec3(.270,.222,.105),dry*.80); }`;
export function hook(m, U, vert, frag, key) {
  m.onBeforeCompile = s => { Object.assign(s.uniforms, U); for (const [a, b] of vert ?? []) s.vertexShader = s.vertexShader.replace(a, b); for (const [a, b] of frag ?? []) s.fragmentShader = s.fragmentShader.replace(a, b); };
  m.customProgramCacheKey = () => key; return m;
}

export function makeGround(L, scene) {
  const { h, U } = L, mat = hook(new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0 }), U,
    [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=position;']],
    [['#include <common>', '#include <common>\nvarying vec3 vW; float sunny=1., cover=0.;' + GLSL],
      ['#include <map_fragment>', `
      vec2 P=vW.xz, uv=(P-O)/SZ; vec4 wy=texture(wayT,uv), ld=texture(landT,uv); float dist=length(vW-eye);
      vec4 n1=texture(nT,P*.031), n2=texture(nT,P*.27), n3=texture(nT,P*1.7+n1.rg*.3); float g=n3.b*.5+n3.a*.5;
      float wood=smoothstep(.25,.75,ld.r+(n1.g-.5)*.5); cover=wood;
      vec3 c=turf(P,ld.g)*(.40+1.15*mix(.5,g,exp(-dist*.02)))*mix(.72,1.22,smoothstep(8.,34.,dist))*(.82+.36*n2.g);
      if(ld.g>.4){ float s=sin((P.x*.8+P.y*.6)*.35); c*=1.+.05*sign(s)*ld.g; }
      vec3 litter=mix(vec3(.110,.074,.044),vec3(.215,.145,.085),n3.b)*(.7+.6*n2.b); litter=mix(litter,vec3(.066,.086,.024)*(.6+.9*n3.g),smoothstep(.42,.62,n1.b*.5+n2.r*.5));
      c=mix(c,litter,wood);
      float wear=smoothstep(.30,.62,wy.r+(n2.g-.5)*.42+(n3.g-.5)*.16);
      vec3 dirt=mix(vec3(.330,.200,.105),vec3(.215,.155,.105),clamp(wood+.35*n1.r,0.,1.))*(.72+.5*n3.b)*(.86+.3*n2.r); dirt=mix(dirt,vec3(.36,.33,.29),step(.80,n3.a)*.35);
      c=mix(c,dirt,wear);
      float tar=smoothstep(.38,.62,wy.g+(n3.g-.5)*.1); c=mix(c,vec3(.085,.085,.088)*(.8+.4*n3.a)*(.9+.2*n1.g),tar);
      c=mix(c,vec3(.115,.095,.065)*(.7+.6*n3.g),smoothstep(.3,.7,wy.b)); c=mix(c,vec3(.050,.045,.030),smoothstep(.12,.5,wy.a));
      sunny=mix(1.,ld.b,smoothstep(58.,82.,dist)); diffuseColor.rgb=c;`],
      ['#include <normal_fragment_maps>', `
      { float k=exp(-dist*.035); vec2 e=vec2(.006,0.); vec2 q=P*1.7; float hh=texture(nT,q).b, hx=texture(nT,q+e.xy).b, hz=texture(nT,q+e.yx).b; vec2 q2=P*.27; float mx=texture(nT,q2+e.xy).g-texture(nT,q2).g, mz=texture(nT,q2+e.yx).g-texture(nT,q2).g;
        vec3 wn=vec3(-(hx-hh)*1.6*k-mx*2.2,0.,-(hz-hh)*1.6*k-mz*2.2); normal=normalize(normal+(viewMatrix*vec4(wn,0.)).xyz); }`],
      ['#include <lights_fragment_end>', `#include <lights_fragment_end>
      reflectedLight.directDiffuse*=sunny; reflectedLight.indirectDiffuse*=mix(vec3(1.),vec3(.98,.86,.62),cover);`]], 'ground');
  const S = 50, grp = new THREE.Group(), fine = [], damp = (i, j) => { for (let b = -1; b <= CELL + 1; b += 1) for (let a = -1; a <= CELL + 1; a += 1) if (L.way(X0 + i * CELL + a, Z0 + j * CELL + b, 3) > .01) return true; return false; };
  const nor = (i, j) => { const a = h[j * NX + Math.max(0, i - 1)], b = h[j * NX + Math.min(NX - 1, i + 1)], c = h[Math.max(0, j - 1) * NX + i], d = h[Math.min(NZ - 1, j + 1) * NX + i], x = a - b, z = c - d, l = Math.hypot(x, 2 * CELL, z); return [x / l, 2 * CELL / l, z / l]; };
  for (let J = 0; J < NZ - 1; J += S) for (let I = 0; I < NX - 1; I += S) {
    const w = S + 1, P = new Float32Array(w * w * 3), N = new Float32Array(w * w * 3), X = []; let k = 0;
    for (let j = J; j <= J + S; j++) for (let i = I; i <= I + S; i++, k += 3) { P.set([X0 + i * CELL, h[j * NX + i], Z0 + j * CELL], k); N.set(nor(i, j), k); }
    for (let j = 0; j < S; j++) for (let i = 0; i < S; i++) { if (L.level(X0 + (I + i + .5) * CELL, Z0 + (J + j + .5) * CELL) > 0 && damp(I + i, J + j)) { fine.push([I + i, J + j]); continue; } const a = j * w + i, b = a + 1, c = a + w, d = c + 1; X.push(a, c, b, b, c, d); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.BufferAttribute(N, 3)); g.setIndex(X); g.computeBoundingSphere();
    const m = new THREE.Mesh(g, mat); m.receiveShadow = true; m.matrixAutoUpdate = false; grp.add(m);
  }
  { // by the water the ground is drawn at 1 m, so the banks run smoothly
    const P = [], N = [], X = []; for (const [i, j] of fine) { const k0 = P.length / 3; for (let b = 0; b <= CELL; b++) for (let a = 0; a <= CELL; a++) { const x = X0 + i * CELL + a, z = Z0 + j * CELL + b, dx = L.at(x - .7, z) - L.at(x + .7, z), dz = L.at(x, z - .7) - L.at(x, z + .7), l = Math.hypot(dx, 1.4, dz); P.push(x, L.at(x, z), z); N.push(dx / l, 1.4 / l, dz / l); } const w = CELL + 1; for (let b = 0; b < CELL; b++) for (let a = 0; a < CELL; a++) { const p = k0 + b * w + a; X.push(p, p + w, p + 1, p + 1, p + w, p + w + 1); } }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setIndex(X); const m = new THREE.Mesh(g, mat); m.receiveShadow = true; m.matrixAutoUpdate = false; grp.add(m); }
  scene.add(grp);
  // the land beyond, out to Harrow and Wembley
  const n = FAR.n, P = new Float32Array(n * n * 3), X = []; for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) { const x = FAR.x + (i + .5) * FAR.s, z = FAR.z + (j + .5) * FAR.s, inn = x > X0 + 60 && x < X0 + W - 60 && z > Z0 + 60 && z < Z0 + D - 60; P.set([x, L.far(x, z) - (inn ? 40 : 1.2), z], (j * n + i) * 3); if (i < n - 1 && j < n - 1) { const a = j * n + i; X.push(a, a + n, a + 1, a + 1, a + n, a + n + 1); } }
  const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.BufferAttribute(P, 3)); fg.setIndex(X); fg.computeVertexNormals();
  const fm = hook(new THREE.MeshStandardMaterial({ roughness: 1 }), U, [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=position;']],
    [['#include <common>', '#include <common>\nvarying vec3 vW;' + GLSL], ['#include <map_fragment>', `vec2 P=vW.xz; vec4 a=texture(nT,P*.0009), b=texture(nT,P*.006), c=texture(nT,P*.031); float town=smoothstep(.40,.52,a.r*.7+a.g*.3);
      vec3 trees=mix(vec3(.030,.052,.018),vec3(.055,.085,.028),b.g), roofs=mix(vec3(.20,.105,.075),vec3(.25,.23,.21),c.g), open=turf(P,.3); vec3 t=mix(trees,roofs,smoothstep(.50,.62,c.b*.55+b.b*.45)); diffuseColor.rgb=mix(mix(open,trees,smoothstep(.45,.6,b.r)),t,town);`]], 'far');
  const f = new THREE.Mesh(fg, fm); f.matrixAutoUpdate = false; f.frustumCulled = false; scene.add(f);
}

// ---------- things that grow in a ring around you; the graphics card moves them along as you walk ----------
function ring(L, scene, { count, size, geo, mat, body, colour, key }) {
  const g = new THREE.InstancedBufferGeometry(); g.index = geo.index; for (const k in geo.attributes) g.setAttribute(k, geo.attributes[k]);
  let s = 11; const r = () => (s = s * 16807 % 2147483647) / 2147483647, a = new Float32Array(count * 4); for (let i = 0; i < a.length; i += 4) a.set([r() * size, r() * size, r(), r()], i);
  g.setAttribute('seed', new THREE.InstancedBufferAttribute(a, 4)); g.instanceCount = count;
  hook(mat, L.U, [['#include <common>', `#include <common>\nattribute vec4 seed; varying vec3 tint; varying float deep; varying vec2 cuv;${GLSL}`], ['#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);'], ['#include <begin_vertex>', `
    vec2 P=seed.xy+${size.toFixed(1)}*floor((eye.xz-seed.xy)/${size.toFixed(1)}+.5); vec2 uv0=(P-O)/SZ; vec4 wy=textureLod(wayT,uv0,0.), ld=textureLod(landT,uv0,0.); float away=length(P-eye.xz), fade=1.-smoothstep(${(size * .36).toFixed(1)},${(size * .495).toFixed(1)},away);
    float turn=seed.z*6.2832, cs=cos(turn), sn=sin(turn), bare=max(max(smoothstep(.22,.5,wy.r),smoothstep(.2,.5,wy.g)),max(smoothstep(.1,.4,wy.b),smoothstep(.12,.4,wy.a))), big=0.; vec3 v=position; cuv=uv; deep=position.y; tint=vec3(1.);
    ${body}
    v*=big; v.xz=mat2(cs,sn,-sn,cs)*v.xz; v.xz+=vec2(sin(time*1.7+P.x*.35+P.y*.2),cos(time*1.3+P.y*.4))*.05*v.y*v.y*step(.02,big);
    vec3 transformed=vec3(P.x,gh(P),P.y)+v; if(big<.02) transformed=vec3(0.,-999.,0.);`]],
    [['#include <common>', '#include <common>\nvarying vec3 tint; varying float deep; varying vec2 cuv;'], ['#include <map_fragment>', colour], ['#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal=normalize((viewMatrix*vec4(0.,1.,0.,0.)).xyz);']], key);
  const m = new THREE.Mesh(g, mat); m.frustumCulled = false; m.receiveShadow = true; m.matrixAutoUpdate = false; scene.add(m); m.full = count; return m;
}
export function makeGrowth(L, scene, cards) {
  const P = [], V = [], X = []; let s = 5; const r = () => (s = s * 16807 % 2147483647) / 2147483647;
  for (let b = 0; b < 5; b++) { const a = r() * 6.28, d = r() * .16, x = Math.cos(a) * d, z = Math.sin(a) * d, f = r() * 6.28, w = .0062 + r() * .0045, h = .55 + r() * .45, lx = Math.cos(a) * (.1 + r() * .22), lz = Math.sin(a) * (.1 + r() * .22), cx = Math.cos(f) * w, cz = Math.sin(f) * w, k = P.length / 3;
    P.push(x - cx, 0, z - cz, x + cx, 0, z + cz, x + lx * .35 - cx * .8, h * .55, z + lz * .35 - cz * .8, x + lx * .35 + cx * .8, h * .55, z + lz * .35 + cz * .8, x + lx, h, z + lz); V.push(0, 0, 1, 0, 0, .55, 1, .55, .5, 1); X.push(k, k + 1, k + 2, k + 1, k + 3, k + 2, k + 2, k + 3, k + 4); }
  const blade = new THREE.BufferGeometry(); blade.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); blade.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 == 1 ? 1 : 0), 3)); blade.setAttribute('uv', new THREE.Float32BufferAttribute(V, 2)); blade.setIndex(X);
  const two = o => new THREE.MeshLambertMaterial({ side: THREE.DoubleSide, ...o });
  const grass = ring(L, scene, { count: 74000, size: 54, geo: blade, mat: two(), key: 'grass', body: `
    float tallness=mix(mix(.24,.60,textureLod(nT,P*.013,0.).g),.10,ld.g); big=tallness*(.65+.7*seed.w)*(1.-bare)*fade*(1.-smoothstep(.30,.72,ld.r)*.93); big*=step(seed.w*.999,1.15-ld.r);
    v.xz*=1.45; tint=turf(P,ld.g)*mix(.85,1.6,fract(seed.w*7.7)); tint=mix(tint,vec3(.40,.33,.15),step(.86,fract(seed.z*9.1))*.7*(1.-ld.g));`, colour: 'diffuseColor.rgb=tint*mix(.42,1.55,clamp(deep,0.,1.));' });
  const cross = (n, w, h) => { const P = [], V = [], X = []; for (let i = 0; i < n; i++) { const a = i / n * Math.PI, c = Math.cos(a) * w, z = Math.sin(a) * w, k = P.length / 3; P.push(-c, 0, -z, c, 0, z, -c, h, -z, c, h, z); V.push(0, 0, 1, 0, 0, 1, 1, 1); X.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 == 1 ? 1 : 0), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(V, 2)); g.setIndex(X); return g; };
  const under = ring(L, scene, { count: 15000, size: 80, geo: cross(3, .62, .85), mat: two({ alphaTest: .4 }), key: 'under', body: `
    float patchy=smoothstep(.38,.60,textureLod(nT,P*.043,0.).g+.12*seed.w); big=(.45+.75*seed.w)*smoothstep(.35,.8,ld.r)*patchy*(1.-bare)*fade; v.y-=.17; tint=mix(vec3(.052,.088,.026),vec3(.118,.150,.044),seed.w)*(.9+.7*fract(seed.z*5.));`,
    colour: 'vec4 lf=texture(leafT,cuv); diffuseColor=vec4(tint*lf.rgb*mix(.45,1.7,clamp(deep*1.2,0.,1.)),lf.a);' });
  const oc = under.material.onBeforeCompile; under.material.onBeforeCompile = s => { oc(s); s.uniforms.leafT = { value: cards }; s.fragmentShader = s.fragmentShader.replace('varying vec2 cuv;', 'varying vec2 cuv; uniform sampler2D leafT;'); };
  const flowers = ring(L, scene, { count: 5200, size: 50, geo: cross(2, .017, .032), mat: two(), key: 'flowers', body: `
    float bed=smoothstep(.52,.66,textureLod(nT,P*.021+.3,0.).g); big=(.7+.7*seed.w)*bed*(1.-bare)*fade*(1.-smoothstep(.1,.4,ld.r))*(1.-ld.g*.8); float up=.30+.35*seed.w; float pick=fract(seed.z*13.+textureLod(nT,P*.009,0.).r*2.);
    tint=pick<.45?vec3(.80,.62,.05):pick<.75?vec3(.80,.80,.74):pick<.9?vec3(.26,.22,.62):vec3(.62,.16,.36); v.y+=up;`, colour: 'if(length(cuv-.5)>.5) discard; diffuseColor.rgb=tint;' });
  return [grass, under, flowers];
}

export function makeWater(L, scene, env) {
  const P = [], X = [], id = new Map(), v = (i, j) => { const k = j * NX + i; if (!id.has(k)) { id.set(k, P.length / 3); P.push(X0 + i * CELL, 10 + L.wq[k] / 100, Z0 + j * CELL); } return id.get(k); };
  for (let j = 0; j < NZ - 1; j++) for (let i = 0; i < NX - 1; i++) { const k = j * NX + i; if ([k, k + 1, k + NX, k + NX + 1].every(q => L.wq[q] >= 0)) { const a = v(i, j), b = v(i + 1, j), c = v(i, j + 1), d = v(i + 1, j + 1); X.push(a, c, b, b, c, d); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(P.map((_, i) => i % 3 == 1 ? 1 : 0), 3)); g.setIndex(X);
  const m = hook(new THREE.MeshStandardMaterial({ color: 0x2a3518, roughness: .06, metalness: 0, envMap: env, envMapIntensity: .42, transparent: true, opacity: .93 }), L.U, [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=position;']],
    [['#include <common>', '#include <common>\nvarying vec3 vW;' + GLSL], ['#include <map_fragment>', 'if(texture(wayT,(vW.xz-O)/SZ).a<.03) discard;'], ['#include <normal_fragment_maps>', `vec2 q=vW.xz*2.3; vec3 a=texture(nT,q*.11+time*vec2(.006,.004)).rgb, b=texture(nT,q*.23-time*vec2(.007,.003)).rgb; float k=.030*exp(-length(vW-eye)*.012); normal=normalize(normal+(viewMatrix*vec4((a.g-.5+b.g-.5)*k,0.,(a.b-.5+b.b-.5)*k,0.)).xyz);`]], 'water');
  const w = new THREE.Mesh(g, m); w.receiveShadow = true; w.matrixAutoUpdate = false; scene.add(w);
}
