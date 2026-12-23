// The one check. Same rules here and on GitHub:  npm run check
//   node tools/check.mjs --author <github name> --base origin/main   also checks who changed what
import fs from 'fs'; import path from 'path'; import { execFileSync } from 'child_process'; import { pathToFileURL } from 'url';
const arg = n => { const i = process.argv.indexOf('--' + n); return i > 0 ? process.argv[i + 1] : null; };
const LIMIT = { areaMB: 12, imageKB: 512, thingKB: 12, things: 150 }, bad = [], say = m => bad.push(m), KB = f => fs.statSync(f).size / 1024;
const walk = d => fs.existsSync(d) ? fs.readdirSync(d, { withFileTypes: true }).flatMap(e => e.isDirectory() ? walk(path.join(d, e.name)) : [path.join(d, e.name).replaceAll('\\', '/')]) : [];
const areas = fs.readdirSync('areas', { withFileTypes: true }).filter(e => e.isDirectory()).map(e => e.name);
for (const id of areas) {
  const dir = `areas/${id}`, files = walk(dir); let a; try { a = JSON.parse(fs.readFileSync(`${dir}/area.json`)); } catch (e) { say(`${dir}/area.json cannot be read: ${e.message}`); continue; }
  const mb = files.reduce((s, f) => s + KB(f), 0) / 1024; if (mb > LIMIT.areaMB) say(`${id} is ${mb.toFixed(1)} MB; the limit is ${LIMIT.areaMB} MB`);
  if (a.things.length > LIMIT.things) say(`${id} has ${a.things.length} things; the limit is ${LIMIT.things}`);
  for (const f of a.base) if (!fs.existsSync(`${dir}/base/${f}`)) say(`${dir}/base/${f} is missing`);
  for (const f of files) if (/\.(png|jpe?g|webp)$/i.test(f) && KB(f) > LIMIT.imageKB) say(`${f} is ${Math.round(KB(f))} KB; the limit is ${LIMIT.imageKB} KB`);
  const have = files.filter(f => f.startsWith(`${dir}/things/`) && f.endsWith('.js')).map(f => path.basename(f, '.js'));
  for (const n of have) if (!a.things.includes(n)) say(`"${n}" is not listed under "things" in ${dir}/area.json, so nobody will see it`);
  for (const n of a.things) {
    const f = `${dir}/things/${n}.js`; if (!fs.existsSync(f)) { say(`${f} is missing`); continue; }
    if (KB(f) > LIMIT.thingKB) say(`${f} is ${KB(f).toFixed(1)} KB; the limit is ${LIMIT.thingKB} KB. Split it`);
    if (/^\s*import\s|\bfetch\(|https?:\/\//m.test(fs.readFileSync(f, 'utf8'))) say(`${f} loads something from outside. Things only use the kit`);
    try { const t = (await import(pathToFileURL(path.resolve(f)))).default, [x, z] = t.at ?? []; if (typeof t.build != 'function') say(`${f} has no build(kit)`); if (!(x >= a.bounds.west && x <= a.bounds.east && -z >= a.bounds.south && -z <= a.bounds.north)) say(`${f} stands outside ${a.name}`); } catch (e) { say(`${f} is broken: ${e.message}`); }
  }
}
const author = arg('author')?.toLowerCase(), base = arg('base');
if (author && base) {
  const may = JSON.parse(fs.readFileSync('OWNERS.json'))[author], changed = execFileSync('git', ['diff', '--name-only', '--no-renames', `${base}...HEAD`], { encoding: 'utf8' }).split('\n').filter(Boolean);
  if (!may) say(`${author} is not in OWNERS.json`); else if (!may.includes('*')) for (const f of changed) if (!may.some(p => f.startsWith(p))) say(`${f} is not in ${author}'s area. Ask its owner`);
}
if (bad.length) { console.log('NOT READY\n- ' + bad.join('\n- ')); process.exit(1); } console.log(`READY: ${areas.length} areas checked`);
