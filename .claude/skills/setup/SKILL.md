---
name: setup
description: First-time setup of this computer for the Greenford world. Use when someone types /setup or has just cloned the project.
---
The person is not technical. Do the work yourself; ask only when you need their click or password. One plain sentence per step.

1. Check `git --version`, `node --version` (20 or newer) and `gh --version`. Install what is missing: on a Mac use `brew` if it is there, otherwise send them to https://nodejs.org (LTS installer) and https://cli.github.com, one at a time, and wait. On Windows use `winget`.
2. `gh auth status`. If not signed in, have them run `gh auth login --web` in a terminal and follow the browser. Then run `gh auth setup-git`.
3. In this folder only, set their name and private address:
   `git config user.name "$(gh api user --jq .login)"` and
   `git config user.email "$(gh api user --jq '"\(.id)+\(.login)@users.noreply.github.com"')"`
4. Check their GitHub name (lower case) is in `OWNERS.json`, and that `gh api repos/emiliod90/greenford --jq .permissions.push` says true. If false, they still have to accept the invitation: https://github.com/emiliod90/greenford/invitations
5. Run `npm run check`. Start `npm run play` in the background and ask them to open http://localhost:5173. No `npm install` is needed.
6. Finish with: which areas are theirs, and "type /start and tell me what you want to see".
