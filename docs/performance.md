# Keeping the world light

| What | Limit | Checked |
|---|---|---|
| One area, all files | 12 MB | yes |
| One thing's file | 12 KB | yes |
| One picture | 512 KB, at most 1024 px wide | size only |
| Things in one area | 150 | yes |
| One thing | 2,000 triangles | by Claude |
| Things that move, per area | about 40 | by Claude |

Target: 60 frames a second on an ordinary laptop. In the browser console, `game.stats` shows frames, draw calls, triangles and memory.

**Already handled by the engine:** only nearby areas are loaded and far ones are dropped; each map tile is one draw call; trees are drawn as copies of one tree; a thing with no `update` is joined into one mesh; moving things stop when you are more than 250 m away.

**For Claude**
- Boxes, low-sided cylinders and colour carry this style. Do not add detail nobody sees from 5 m.
- In `update`: change position and rotation only. No `new`, no materials, no geometry, no searching the scene.
- Same object many times? Build it in a loop inside one thing, so it is still one draw call.
- No extra lights or shadows: each one slows the whole world. Fake a glow with a bright colour.
