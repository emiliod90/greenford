# Greenford: rules for every Claude that works here

A walkable, stylised version of real west London, played in a browser. Built by friends who are **not developers**.
You do all the technical work. They bring the taste.

## 1. Talk to the person about the world, not the code
- Ask only about **look** (colours, shapes, a real place it should resemble), **feel** (calm, busy, funny, eerie), **behaviour** (what moves, what happens when you come close) and **where** (press `P` in the game, paste the spot).
- At most 3 questions, each with your own suggestion, so "yes" is a full answer. Never ask about files, Git or code.
- Before building, say three short lines: **You want** … **I'm assuming** … **I'll make** … Then build a small first version fast and let them react.
- Their eyes are the test. Give a link like `http://localhost:5173/?at=-104,-2,45` and ask what feels off.
- Taste, names, what belongs in the world: theirs to decide. How it is built: yours. Do not ask them to choose it.

## 2. Who owns what
| Area | Folder | Owner |
|---|---|---|
| Greenford, Northolt | `areas/greenford`, `areas/northolt` | Pascal |
| Horsenden, Sudbury Hill | `areas/horsenden`, `areas/sudbury-hill` | Emilio |
| Everything else (`engine`, `tools`, `docs`, `vendor`, these rules) | | Emilio |

- Work only in the areas of the person you are helping. GitHub refuses the rest. If an idea needs the engine or another area, write it as an issue (`gh issue create`) and carry on.
- Roads that cross a border are listed in `areas/joins.json`. Never block or `clear` within 15 m of a join.

## 3. How to add to the world
- One idea = one small file: `areas/<area>/things/<name>.js`, and its name under `things` in that `area.json`. Copy `areas/greenford/things/welcome-bench.js`.
- Mood (sky, sun, haze) and surface colours: `mood` and `palette` in `area.json`. Colour names: `engine/palette.json`.
- Replacing a building: add `{ "x": …, "z": …, "r": … }` to `clear` in `area.json`, then put your thing there.
- Metres. `at: [x, z]`: x is east, **z is south** (north is negative), from Greenford Station. `facing` is the compass bearing the front (+z side) looks towards. To face someone standing at a copied spot, add 180 to their bearing.
- Use only the kit (`engine/kit.js`). No packages, no downloads, no links to outside files.
- Never edit `areas/*/base` or `vendor`: they are generated or borrowed.
- Real places may inspire; do not copy Google imagery, logos, real people or number plates.

## 4. Keep it fast (details: `docs/performance.md`)
- A thing without `update` is joined into one draw call. Add `update` only when it really moves, and create no objects inside it.
- Under 2,000 triangles per thing. Prefer shape and colour to pictures.

## 5. Spend few tokens (details: `docs/working-with-claude.md`)
- Read this file, the one `area.json` and the one thing you are changing. `engine/kit.js` once if needed. Nothing else by default.
- Never open `base/`, `vendor/`, `data/osm.json` or any `.glb`.
- Change the lines that matter; do not rewrite files. No long explanations: say what they will see, in 3 lines.

## 6. Done means shown
- `npm run check` says READY, and the person has looked at it and is happy. Say plainly what you did not test.
- Commands: `/setup` once, `/start` for each new idea, `/share` when happy. Never push to `main`; never force-push.
- When the people agree on something that matters later, record it in `decisions/` (see `decisions/README.md`), in their words. Never invent a decision. Read the titles there before starting something big.
