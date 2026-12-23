# How we work together

**One grid, four areas.** Every area uses the same map grid, measured in metres from Greenford Station. The areas touch but never overlap, and each lives in its own folder. So two people never edit the same file, and the roads meet without anyone joining them up.

| Area | West–east | South–north |
|---|---|---|
| Northolt | -2350 to -650 | -400 to 1300 |
| Greenford | -650 to 650 | -650 to 650 |
| Horsenden | 650 to 1950 | -650 to 650 |
| Sudbury Hill | -650 to 1950 | 650 to 2250 |

**Joining roads** are in `areas/joins.json`. Examples: Hill Rise (Greenford–Northolt), Greenford Road (Greenford–Sudbury Hill), Green Park Way (Greenford–Horsenden), Horsenden Lane North (Horsenden–Sudbury Hill). Both sides keep those roads as they are for 15 m either side.

**A change, start to finish:** `/start` gets the latest world and a private copy → you and Claude shape it → `/share` checks it and asks Emilio → Emilio approves → the public game updates itself.

**Small and often.** One idea per share, shared the same day. That is what prevents conflicts.

**What GitHub enforces:** nobody but Emilio can change the main version directly; every change needs his approval; the check refuses files outside your own areas, broken things and oversized files.

**Need something from the engine?** (cars, talking, weather, sound) Ask Claude to write it as an issue. Emilio adds it once, for all areas.
