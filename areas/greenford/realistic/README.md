# The realistic Greenford: how it is made
Written for Emilio and his Claude, so the same method can be used elsewhere.

**Status:** a test, not part of the game. Nothing here is loaded by the world, and nothing in the world has changed. Whether it goes in is still open: see `decisions/2026-12-23-realistic-greenford.md`.

**What it shows so far:** Greenford Station inside and out, the railway bridge and the shops on Oldfield Lane North on a sunny afternoon, and a train ride west to West Ruislip.

**New in this version**
- **The ride.** Trains stop at Greenford, Northolt, South Ruislip, Ruislip Gardens and West Ruislip, at true distances. The doors open, you walk on, sit or stand, and get off at any stop. The inside of the train is modelled.
- **People** who walk and stand naturally, on the street and on the trains.
- **Traffic.** Cars and buses drive along Oldfield Lane North, stop at the lights and stop for you.
- **Surfaces** from free published materials: brick, paving, road, stone, tiles, grass and leaves.
- **Sound** made by the browser: trains, doors, beeps, birds and spoken stop names.

## What we use
- **Blender 5.3, run from Python** (the `bpy` module). Everything is built by script, so nobody has to model by hand.
- **Baked light.** Blender works out the soft light and shade slowly, once, and saves it as pictures. The browser only draws the sun and its shadows live.
- **three.js 0.180** in the browser, with a soft glow and a light film grade on top. The test page loads it from jsDelivr, not from `vendor`.
- **Signs and sky** are made by our own scripts. Brick, paving and other surfaces, the people and the bus come from outside: see the sources below.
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

**Added in this version**

| File | What it does |
|---|---|
| `ride.js` | the timetable, door times and sounds |
| `line.js` | draws the track, banks, houses and trees between the stations |
| `street.js` | street furniture, traffic lights, cars and buses |
| `credits.txt` | the credits shown on the page |
| `build3.py` | rebuilds the small street objects without redoing the light |
| `deploy3.py` | packs the finished parts for the page |
| `line/` | works out the route from the map and lays out houses and trees |
| `stations/` | builds the four stations west of Greenford and their signs |
| `train/` | builds the train, inside and out |
| `street/` | builds the cars, street furniture and the changed bus |
| `surfaces/`, `people/` | prepare the outside surfaces and people |

`walk.js` and `index.html` are the new versions. `build.py` and the light are unchanged.

## Order to run them
1. `tex.py`, `tex2.py`, `signs.py`
2. `build.py`
3. `bake.py uv`
4. `bake.py inside 2048 40 in`, then `bake.py static 2560 24 st`. This took about half an hour on two processor cores with no graphics card
5. `uvdump.py`, `pack.py`, `export.py`
6. The scripts in `line/`, `train/`, `stations/` (signs first), `street/`, `surfaces/` and `people/`, in any order. The last three need their outside files downloaded first
7. `build3.py`, then `deploy3.py`. These write to a folder called `site3`, which starts as a copy of `site`

Python needs `bpy`, `numpy`, `opencv-python`, `scipy`, `pillow` and `pyoidn`. The scripts contain the folder `/home/claude/gw/`: change it to your own. Put `index.html` and `walk.js` in a folder called `site` inside it. If you change a building, the light has to be baked again.

## Coordinates
Metres. The scripts turn the map so the railway runs straight along x. From the shared grid (e = metres east of Greenford Station, n = metres north):

```
x = (e + 81.5) * 0.934  + (n + 31.5) * 0.3573    along the railway, roughly east
y = (n + 31.5) * 0.934  - (e + 81.5) * 0.3573    across it, roughly north
```

In Blender z is up. On the page, x stays x, up is y, and south is z (z = -y). Pavement is 0.125 high and the platforms are 10.1.

## Adding or replacing a station
South Ruislip, Ruislip Gardens and West Ruislip are basic on purpose, so Emilio can replace them. Northolt is the detailed example.

A station is one GLB model plus one entry in `stations.json`. The page puts it in the right place, so model it around its own middle:

- Metres, y up. The origin is the middle of the platform at the top of the rails (y = 0).
- x runs along the track, with +x pointing back towards Greenford. z runs across it, with north at -z.
- The platform top is at y = 0.78, level with the train floor. Its edges are at z = -4.1 and z = +4.1, and it is about 130 m long.
- Track centres are at z = -5.65 (towards Greenford) and z = +5.65 (towards West Ruislip).
- Keep the space between z 4.15 and 7.4 on both sides clear, from y -0.3 to 4.2. Trains pass there.
- The page draws the track, banks and nearby houses.
- Vertex colours are multiplied in, so use them for soft shade. Materials go by name, such as `redbrick` or `slabs`.

```
{ "file": "southruislip.glb", "name": "South Ruislip",
  "floor":  [ { "p": [[-65,-4.1],[65,-4.1],[65,4.1],[-65,4.1]], "y": 0.78 } ],
  "solids": [ [x1, z1, x2, z2] ],                  walls you cannot walk through
  "edges":  [ [-65,-4,65,-4], [-65,4,65,4] ] }     platform edges, open at train doors
```

`deploy3.py` packs `southruislip.glb` into the `southruislip.json` that the page loads.

## Outside sources
| What | Source | Licence | Size as used |
|---|---|---|---|
| 8 people and their movements | Microsoft Rocketbox Avatar Library, github.com/microsoft/Microsoft-Rocketbox. Recoloured, bags added | MIT, (c) 2020 Microsoft. The licence text must travel with the files | 9.1 MB |
| Bus | "London Bus 3D" by Vasyl Pavlyuchok, github.com/vasyl-pavlyuchok/london-bus-3d. Adverts removed, resized, new wheels, lamps, plates and blind | CC BY 4.0. The credit must show on the page | 0.6 MB |
| 15 surfaces and leaves | Poly Haven and ambientCG, from github.com/zuujis-cc0. Some recoloured | CC0 | 9.1 MB |

The station, bridge, shops, train, cars, street furniture and sounds are our own.

## The big files, which are not in this project
Pascal's side holds them. The whole page is about 31 MB. Those from our own scripts can be rebuilt; the rest are in the table above.

| File | Size |
|---|---|
| `model.json` and `props.json`, the street and station | 1.9 MB and 1.1 MB |
| `train.json` | 1.6 MB |
| `person_1.json` to `person_8.json` | 9.1 MB together |
| Bus, four cars and street furniture | about 2.7 MB together |
| Four stations and their signs | about 1.7 MB together |
| 15 surfaces, three pictures each, and `leaf.png` | about 9.1 MB together |
| `light.jpg` and `light2.jpg`, baked light | 1.1 MB and 0.6 MB |
| `sky.jpg`, `signs.jpg`, `signs2.jpg`, `interior.jpg` | 1.8 MB together |
| `line.json`, `world.json`, `stations.json` | about 0.3 MB together |

**These are larger than this project's rules allow:** 12 KB for a thing and 12 MB for an area. Changing that, or choosing somewhere else to keep big files, is Emilio's decision.

## Who does what next
- Pascal is building Greenford.
- Pascal understands that Emilio will build Ruislip. There is nothing for Ruislip in this project yet. Emilio, please confirm.
- The three Ruislip stations and the ride to them work now. Emilio can replace the stations one at a time, as described above.
