---
name: approve
description: For Emilio only. Look at a friend's shared change and put it in the main version.
---
1. `gh pr list`. For the one he picks: `gh pr checks <n>` and `gh pr diff <n> --name-only`. Stop if the check failed or files fall outside the author's areas.
2. `gh pr checkout <n>`, start `npm run play`, and give him the link to the spot with a 2-line summary of what changed.
3. Only after he says yes: `gh pr review <n> --approve` and `gh pr merge <n> --squash --delete-branch`. Then `git switch main` and `git pull`.
