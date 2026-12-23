---
name: start
description: Begin a new idea in the Greenford world from the latest version. Use when someone types /start or describes something new they want to see.
---
1. `git status --short`. If there is unshared work, ask in plain words: share it first, or carry on with it? Never throw it away.
2. `git fetch origin`, then `git switch -c <their-github-name>/<two-or-three-words> --no-track origin/main`.
3. If the game is not already open, start `npm run play` in the background: http://localhost:5173
4. If they have not said what they want, ask: "What do you want to see, how should it feel, and where?" (`P` in the game copies a spot).
5. Say the three lines from AGENTS.md part 1. Then build a small first version, give them the link to the spot, and ask what feels off. Repeat until they are happy.
6. Remind them to type `/share`.
