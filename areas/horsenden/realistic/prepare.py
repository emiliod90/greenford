"""Turn open map and laser height data into the files the Horsenden page loads.
  uv run --with numpy --with scipy --with opencv-python-headless --with pillow python prepare.py <height folder> <data/osm.json> <out folder>
Height folder: dtm.tif, dsm_first.tif, dsm_last.tif (1 m, E 514900-517500, N 183200-185600) and far.tif (50 m), Environment Agency, OGL v3.
Grid: metres from Greenford Station, x east, z south."""
import sys, json, gzip, math
import numpy as np, cv2
from scipy import ndimage as nd
from PIL import Image
H, OSM, OUT = sys.argv[1] + '/', sys.argv[2], sys.argv[3] + '/'
X0, Z0, W, D = 18, -1722, 2600, 2400                      # west and north edge, size in metres
def tif(n):
    a = np.array(Image.open(H + n)).astype('f4'); bad = (a < -50) | (a > 400) | ~np.isfinite(a)
    if bad.any(): a = a[tuple(nd.distance_transform_edt(bad, return_distances=False, return_indices=True))]
    return a
def save(n, b): open(OUT + n, 'wb').write(gzip.compress(b, 9, mtime=0)); print(n, len(gzip.compress(b, 9)) // 1024, 'KB')
def grey(n, a, q=72):
    cv2.imwrite(OUT + n + '.webp', np.clip(a, 0, 255).astype('u1'), [cv2.IMWRITE_WEBP_QUALITY, q]); import os; print(n, os.path.getsize(OUT + n + '.webp') // 1024, 'KB')
dtm, first, last = tif('dtm.tif'), tif('dsm_first.tif'), tif('dsm_last.tif')
osm = json.load(open(OSM, encoding='utf8')); ways = osm['ways']
px = lambda p: np.round((np.array(p, 'f8') - [X0, Z0]) * 16).astype('i4')
near = lambda p: any(X0 - 50 < x < X0 + W + 50 and Z0 - 50 < z < Z0 + D + 50 for x, z in p)
ways = [w for w in ways if near(w['p'])]
def fill(test):
    m = np.zeros((D, W), 'u1')
    for w in ways:
        if test(w['t']) and len(w['p']) > 3 and w['p'][0] == w['p'][-1]: cv2.fillPoly(m, [px(w['p'])], 255, cv2.LINE_AA, 4)
    return m
def lines(test, width):
    m = np.zeros((D, W), 'u1')
    for w in ways:
        k = width(w['t']) if test(w['t']) and not w['t'].get('tunnel') else 0
        if k:
            t = np.zeros_like(m) if False else m; cv2.polylines(t, [px(w['p'])], False, 255, max(1, round(k)), cv2.LINE_AA, 4)
    return m
# --- ways and land
HALF = dict(motorway=14, trunk=14, primary=11, secondary=9, tertiary=8, residential=7, unclassified=6, living_street=6, service=4)
FOOT = dict(footway=2, path=2, cycleway=2, bridleway=3, track=3, steps=2, pedestrian=3)
road = lines(lambda t: t.get('highway') in HALF, lambda t: HALF[t['highway']]); path = lines(lambda t: t.get('highway') in FOOT, lambda t: FOOT[t['highway']])
water = fill(lambda t: t.get('natural') == 'water'); canal = lines(lambda t: t.get('waterway') == 'canal', lambda t: 12); wet = np.maximum(water, canal)
stream = lines(lambda t: t.get('waterway') in ('stream', 'ditch', 'drain'), lambda t: 2)
rail = lines(lambda t: t.get('railway') in ('rail', 'subway', 'light_rail'), lambda t: 6)
short = np.maximum.reduce([fill(lambda t: t.get('leisure') in ('golf_course', 'pitch', 'playground') or t.get('landuse') in ('recreation_ground', 'cemetery')), 0 * road])
green = np.maximum.reduce([fill(lambda t: t.get('leisure') in ('park', 'golf_course', 'nature_reserve', 'pitch', 'garden') or t.get('landuse') in ('recreation_ground', 'cemetery', 'meadow', 'forest', 'allotments') or t.get('natural') in ('wood', 'scrub', 'grassland'))])
# --- buildings and trees: roofs are smooth and solid, trees are rough and let the laser through
hf, hl = first - dtm, last - dtm; hf[wet > 0] = 0
rough = nd.uniform_filter(np.abs(nd.laplace(nd.gaussian_filter(last, .6))), 5); see = nd.uniform_filter(((first - last) > .6).astype('f4'), 5)
osmb = fill(lambda t: bool(t.get('building')))
b = (hl > 2.3) & (rough < .62) & (see < .42) & ((green < 128) | (osmb > 0)); b |= (osmb > 0) & (hl > 2)
b = cv2.morphologyEx(b.astype('u1'), cv2.MORPH_OPEN, np.ones((3, 3), 'u1')); b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((3, 3), 'u1')); b[road > 128] = 0
rects, blocks = [], []
def rows(q):  # cut a terrace into house-sized pieces, so each gets its own roof
    c = q.mean(0); u = np.linalg.svd(q - c, full_matrices=False)[2][0]; t = (q - c) @ u; L = t.max() - t.min()
    if L < 15 or len(q) < 60: return [q]
    k = round(L / 11); e = np.linspace(t.min(), t.max() + .01, max(2, k) + 1); return [q[(t >= a) & (t < b)] for a, b in zip(e, e[1:])]
n, lab, st, _ = cv2.connectedComponentsWithStats(b, connectivity=4)
for i in range(1, n):
    x, y, w, h, a = st[i]
    if a < 28: continue
    m = (lab[y:y+h, x:x+w] == i).astype('u1'); hh = hl[y:y+h, x:x+w][m > 0]; top, eave = np.percentile(hh, [92, 30]); cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); c = max(cs, key=len); (cx, cy), (rw, rh), ang = cv2.minAreaRect(c); rw += 1; rh += 1
    if a < 620 and a / (rw * rh) > .62 and min(rw, rh) > 3.2: rects.append([round(X0 + x + cx + .5, 1), round(Z0 + y + cy + .5, 1), round(rw, 1), round(rh, 1), round(ang), round(float(eave), 1), round(float(max(top - eave, .3)), 1)])
    elif a / max(1, len(c) / 2) < 7.5 and eave < 12 and a < 5000:  # long and thin: a terrace
        yy_, xx_ = np.nonzero(m); parts = [np.c_[xx_, yy_].astype('f4')]
        for _ in range(3): parts = [z for q in parts for z in (rows(q) if len(q) else [])]
        for q in parts:
            if len(q) < 22: continue
            (cx, cy), (rw, rh), ang = cv2.minAreaRect(q); z = hl[y + q[:, 1].astype(int), x + q[:, 0].astype(int)]; t2, e2 = np.percentile(z, [92, 30])
            if min(rw, rh) > 2.5: rects.append([round(X0 + x + cx + .5, 1), round(Z0 + y + cy + .5, 1), round(rw + 1, 1), round(rh + 1, 1), round(ang), round(float(e2), 1), round(float(max(t2 - e2, .3)), 1)])
    else:
        p = cv2.approxPolyDP(c, 1.3, True)[:, 0]
        if len(p) > 2: blocks.append([round(float(np.median(hh)), 1), [[int(X0 + x + q[0]), int(Z0 + y + q[1])] for q in p]])
bm = cv2.dilate((b > 0).astype('u1'), np.ones((3, 3), 'u1')) > 0
veg = np.where(bm | (road > 200) & (hf > 9), 0, np.clip(hf, 0, 32)); veg[rail > 0] = 0
crown = nd.gaussian_filter(nd.maximum_filter(veg, 3), 1.3); tall = np.maximum(nd.maximum_filter(veg, 5), 0)
peak = (crown == nd.maximum_filter(crown, size=5)) & (tall > 3.6) & (crown > 1.6)
ys, xs = np.nonzero(peak); order = np.argsort(-tall[ys, xs]); taken = np.zeros((D, W), bool); trees = []
for k in order:
    y, x = ys[k], xs[k]; h = float(tall[y, x]); r = min(7.5, max(1.7, .28 * h))
    if taken[y, x]: continue
    q = max(1, int(r * .74)); taken[max(0, y-q):y+q+1, max(0, x-q):x+q+1] = True; trees.append((x, y, h, r))
low = (veg > .9) & (veg <= 3.8) & (path < 60) & (road < 60) & ~bm & (green > 100); low = nd.uniform_filter(low.astype('f4'), 3) > .55
ys, xs = np.nonzero(low); keep = ((ys * 7 + xs * 3) % 11 == 0); bush = [(x, y, float(veg[y, x]), 0) for y, x in zip(ys[keep], xs[keep])]
rng = np.random.default_rng(5)
def pack(L, hs):  # x and z in decimetres, height and radius in hs steps
    a = np.zeros(len(L), dtype=[('x', '<u2'), ('z', '<u2'), ('h', 'u1'), ('r', 'u1')])
    for i, (x, y, h, r) in enumerate(L): a[i] = (int((x + rng.random()) * 10), int((y + rng.random()) * 10), min(255, int(h * 8)), min(255, int(r * 20)))
    return a.tobytes()
save('trees.gz', pack(trees, 8)); save('bushes.gz', pack(bush, 8)); print('trees', len(trees), 'bushes', len(bush), 'houses', len(rects), 'blocks', len(blocks))
save('houses.gz', json.dumps({'r': rects, 'b': blocks}, separators=(',', ':')).encode())
# --- ground: 4 m grid, with the canal and ponds cut in; water sits at the level the laser saw
g = nd.gaussian_filter(dtm, .8); levels = []; n, lab, st, _ = cv2.connectedComponentsWithStats((wet > 128).astype('u1'))
surf = np.full((D, W), np.nan, 'f4')
for i in range(1, n):
    if st[i][4] < 60: continue
    m = lab == i; lv = float(np.percentile(dtm[m], 35)); surf[m] = lv; levels.append((int(st[i][4]), round(lv, 2)))
print('water', sorted(levels, reverse=True)[:12])
wm = ~np.isnan(surf); wide = nd.binary_dilation(wm, iterations=2); i2 = nd.distance_transform_edt(wide, return_distances=False, return_indices=True); i3 = nd.distance_transform_edt(~wm, return_distances=False, return_indices=True)
g = np.where(wide, np.maximum(nd.gaussian_filter(g, 2)[tuple(i2)], surf[tuple(i3)] + .35), g)  # the page cuts the water in, at 1 m
g[stream > 100] -= .35; g = nd.gaussian_filter(g, .7)
yy, xx = np.meshgrid(np.minimum(np.arange(D // 4 + 1) * 4, D - 1), np.minimum(np.arange(W // 4 + 1) * 4, W - 1), indexing='ij')
q = np.round((g[yy, xx] - 10) * 100).astype('i4'); d = np.diff(q, axis=1, prepend=0); save('ground.gz', d.astype('<i2').tobytes()); print('ground', q.shape, q.min() / 100 + 10, q.max() / 100 + 10)
idx = nd.distance_transform_edt(~wm, return_distances=False, return_indices=True); ws = surf[tuple(idx)]; wd = nd.distance_transform_edt(~wm)
near4 = nd.minimum_filter(wd, 9)[yy, xx] < 1; wq = np.where(near4, np.round((ws[yy, xx] - 10) * 100), -1).astype('<i2'); save('water.gz', wq.tobytes())
# --- canal line
line = [p for w in ways if w['t'].get('waterway') == 'canal' for p in w['p'] if X0 < p[0] < X0 + W and Z0 < p[1] < Z0 + D]
level = float(sorted(levels, reverse=True)[0][1]); json.dump({'canal': [[round(v, 1) for v in p] for p in line], 'level': level}, open(OUT + 'site.json', 'w'), separators=(',', ':'))
# --- far land, 50 m
f = np.array(Image.open(H + 'far.tif')).astype('f4'); f[(f < -50) | (f > 400)] = 20; print('far', f.shape, f.min(), f.max()); save('far.gz', np.round(f * 10).astype('<i2').tobytes())
# --- pictures the ground shader reads. 1 m: path, road, roofs. 2 m: wood floor, short grass, light
sm = lambda a, s=.6: np.clip(nd.gaussian_filter(a.astype('f4'), s), 0, 255)
grey('path', sm(path, .5)); grey('road', sm(road, .5)); grey('hard', sm(rail, .5)); grey('wet', nd.gaussian_filter(np.where(wm, np.maximum(wet, 128), 0).astype('f4'), 1.1), 85)
can = nd.uniform_filter((veg > 4).astype('f4'), 9); wood = fill(lambda t: t.get('natural') == 'wood' or t.get('landuse') == 'forest')
floor = np.clip(np.maximum(can * 1.5, nd.uniform_filter(wood / 255., 5) * .85), 0, 1) * 255
top = np.where(bm, hl, nd.grey_closing(np.clip(veg, 0, 30), 7) * .92) + dtm; az, el = math.radians(238), math.radians(43); dx, dy = math.sin(az), -math.cos(az); lit = np.ones((D, W), 'f4')
for t in range(2, 46, 1):
    s = nd.shift(top, (-dy * t, -dx * t), order=0, mode='nearest'); lit = np.minimum(lit, np.clip(1 - (s - dtm - t * math.tan(el)) / 1.5, 0, 1))
half = lambda a: cv2.resize(a.astype('f4'), (W // 2, D // 2), interpolation=cv2.INTER_AREA)
grey('floor', half(floor)); grey('short', half(sm(short, 1.5))); grey('light', half(nd.gaussian_filter(lit, .8) * 255))
if len(sys.argv) > 4:  # a picture to check the split by eye
    v = np.dstack([np.full((D, W), 205.)] * 3); v[green > 100] = (190, 225, 190); v[path > 90] = (90, 150, 220); v[road > 128] = (150, 150, 150); v[wm] = (230, 180, 120); v = v.astype('u1').copy()
    for cx, cz, w, h, a, e, k in rects: cv2.fillPoly(v, [cv2.boxPoints(((cx - X0, cz - Z0), (w, h), a)).astype('i4')], (60, 60, 200))
    for h, p in blocks: cv2.fillPoly(v, [np.array(p) - [X0, Z0]], (160, 40, 130))
    for x, y, h, r in trees: cv2.circle(v, (int(x), int(y)), int(r), (30, 110 if h < 12 else 70, 20), 1)
    cv2.imwrite(sys.argv[4], v)
