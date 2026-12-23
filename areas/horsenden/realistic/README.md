# Horsenden Hill, realistic: a first walk
A separate page, not part of the simple world. Play: https://emiliod90.github.io/greenford/areas/horsenden/realistic/ or, on your own computer, `npm run play` and open http://localhost:5173/areas/horsenden/realistic/

![The view to Harrow, the oak wood, the footbridge and the trig pillar](preview.jpg)

**Real:** the shape of the ground (1 m laser survey), where trees and houses stand and how tall they are, paths, roads and the canal (OpenStreetMap), Wembley's arch and Harrow's hill at their true place and size.
**Made up:** the kind of each tree, colours of houses, flowers, boats, benches, sounds. The laser survey can be a few years old, and the woods look thinner where it was flown in winter.

| File | What it does |
|---|---|
| `prepare.py` | turns the height data and `data/osm.json` into `data/`. How to run it is at the top of the file |
| `land.js` | ground, grass, flowers, water |
| `trees.js` | grows six tree shapes and plants them where the laser found trees |
| `built.js` | houses, bridges, boats, hilltop things, Wembley |
| `main.js` | walking, light, sky, sound |

To use this method for another area: fetch its heights, change the four edge numbers at the top of `prepare.py` and `land.js`, and run `prepare.py`. Positions use the shared grid: metres from Greenford Station, x east, z south.
Add `?at=x,z,bearing` to the link to start at a spot; press P to copy one.
