---
name: share
description: Check finished work and send it to Emilio for approval. Use when someone types /share or says they are happy with a change.
---
1. `npm run check`. Fix what it reports. Do not share until it says READY.
2. Did they agree on something that will matter later? Offer to record it in `decisions/`, in their words.
3. `git add` only the files of this idea, commit with a short plain message, then `git fetch origin` and `git merge origin/main`. If that conflicts, keep both people's work; if unsure, ask. Run the check again.
4. `git push -u origin HEAD`, then `gh pr create --base main` using `.github/pull_request_template.md`: what you will see, where to look, who decided.
5. Give them the link and say: "Emilio has to approve it. It then appears in the public game a minute or two later."
