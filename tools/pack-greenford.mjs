// Repack the original Greenford meshes (folder of .glb files given as argument) into areas/greenford/base.
import fs from 'fs'; import { readTriangles } from './glb.mjs'; import { pack } from './pack.mjs';
const dir = process.argv[2], solid = [], soft = [];
for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.glb'))) (f.includes('soft') ? soft : solid).push(...readTriangles(dir + '/' + f));
const file = 'areas/greenford/area.json', area = JSON.parse(fs.readFileSync(file)); area.base = pack('greenford', solid, soft);
fs.writeFileSync('areas/greenford/base/trees.json', '[]'); fs.writeFileSync(file, JSON.stringify(area, null, 2) + '\n');
console.log('greenford triangles', [...solid, ...soft].reduce((s, [, t]) => s + t.length / 9, 0), 'files', area.base.length);
