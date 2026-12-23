// Write tiles as compressed .glb files into areas/<id>/base and return their names.
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { createRequire } from 'module';
import { writeGlb, tile } from './glb.mjs';
const cli = createRequire(import.meta.url).resolve('gltfpack/cli.js');
export function pack(area, solid, soft) {
  const dir = path.join('areas', area, 'base'), tmp = path.join(dir, 'tmp.glb'), names = [];
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  for (const [kind, bags] of [['solid', solid], ['soft', soft]]) for (const [k, bag] of Object.entries(tile(bags))) {
    const f = `${kind}_${k}.glb`; writeGlb(tmp, bag);
    execFileSync(process.execPath, [cli, '-i', tmp, '-o', path.join(dir, f), '-c', '-km', '-vp', '16'], { stdio: 'pipe' }); names.push(f);
  }
  fs.rmSync(tmp, { force: true }); return names.sort();
}
