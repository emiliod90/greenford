# The realistic Greenford: how it is made
Written for Emilio and his Claude, so the same method can be used elsewhere.

**Status:** a test, not part of the game. Nothing here is loaded by the world, and nothing in the world has changed. Whether it goes in is still open: see `decisions/2026-12-23-realistic-greenford.md`.

**What it shows so far:** Greenford Station inside and out, the railway bridge and the shops on Oldfield Lane North on a sunny afternoon. You can walk through the ticket hall and gates, up the stairs or escalator to the platforms, and watch trains stop. People, cars, buses and trees are included.

## What we use
- **Blender 5.3, run from Python** (the `bpy` module). Everything is built by script, so nobody has to model by hand.
- **Baked light.** Blender works out the soft light and shade slowly, once, and saves it as pictures. The browser only draws the sun and its shadows live.
- **three.js 0.180** in the browser, with a soft glow and a light film grade on top. The test page loads it from jsDelivr, not from `vendor`.
- **Pictures for brick, paving, signs and sky** are all made by our own scripts. No outside models or downloaded textures are used so far.
- Street layout comes from `data/osm.json` (OpenStreetMap). The look was checked against openly licensed photos. Shop names are made up, and no real logos or Google images are used.

## The files here
| File | What it does |
|---|---|
| `tex.py`, `tex2.py` | make the surfaces, the sky and the station signs |
| `signs.py` | makes the shop signs and shop interiors |
| `build.py` | builds the street and saves the Blender scene |
| `station.py`, `life.py` | parts that `build.py` reads: the station, then people, cars, shop rooms and trees |
| `common.py` | materials and lights shared by the scripts |
| `bake.py`, `uvdump.py`, `pack.py` | work out the light, clean it up and save it |
| `export.py` | writes the model for the browser |
| `index.html`, `walk.js` | the page you walk around in. It will not run from here, because the big files below are missing |

## Order to run them
1. `tex.py`, `tex2.py`, `signs.py`
2. `build.py`
3. `bake.py uv`
4. `bake.py inside 2048 40 in`, then `bake.py static 2560 24 st`. This took about half an hour on two processor cores with no graphics card
5. `uvdump.py`, `pack.py`, `export.py`

Python needs `bpy`, `numpy`, `opencv-python`, `scipy`, `pillow` and `pyoidn`. The scripts contain the folder `/home/claude/gw/`: change it to your own. Put `index.html` and `walk.js` in a folder called `site` inside it. If you change a building, the light has to be baked again.

## Coordinates
Metres. The scripts turn the map so the railway runs straight along x. From the shared grid (e = metres east of Greenford Station, n = metres north):

```
x = (e + 81.5) * 0.934  + (n + 31.5) * 0.3573    along the railway, roughly east
y = (n + 31.5) * 0.934  - (e + 81.5) * 0.3573    across it, roughly north
```

In Blender z is up. On the page, x stays x, up is y, and south is z (z = -y). Pavement is 0.125 high and the platforms are 10.1.

## The big files, which are not in this project
Pascal's side holds them. All of them come from the scripts above, so they can be rebuilt.

| File | Size |
|---|---|
| `model.json`, the whole model, packed | 6.8 MB |
| 15 surfaces, three pictures each (`<name>_c.jpg`, `_n.jpg`, `_r.jpg`) | about 12 MB together |
| `light.jpg` and `light2.jpg`, baked light for the street and the station | 1.1 MB and 0.6 MB |
| `sky.jpg` | 0.6 MB |
| `signs.jpg`, `signs2.jpg`, `interior.jpg` | 1.1 MB together |
| `leaf.png`, `gutter.png`, `macro.jpg` | 0.3 MB together |
| `world.json`, where you can walk | 19 KB |

**These are larger than this project's rules allow:** 12 KB for a thing and 12 MB for an area. Changing that, or choosing somewhere else to keep big files, is Emilio's decision.

## Who does what next
- Pascal is building Greenford.
- Pascal understands that Emilio will build Ruislip. There is nothing for Ruislip in this project yet. Emilio, please confirm.
- Being made now: more realistic surfaces, vehicles and people, and a train you can ride west through Northolt, South Ruislip and Ruislip Gardens to West Ruislip. The Ruislip stations will be basic, so Emilio can replace them.
- That next version may use outside models and pictures. If it does, their source and licence will be listed here.
