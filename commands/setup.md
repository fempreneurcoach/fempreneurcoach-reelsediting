---
description: Set up Fempreneur Reels on this computer, or check it after an update
---
Run Fempreneur Reels' setup: `sh "${CLAUDE_PLUGIN_ROOT}/skills/reels/setup/setup.sh"`, and keep going until it prints
READY. It fetches everything the kit needs into its own folder (`~/fempreneur-reels/`), so nothing needs installing by
hand: if a line says MISSING, do the fix it prints yourself, then run setup again. Tell the creator in plain words
what it's doing while it runs (the first time takes 10 to 20 minutes). When it prints READY, say so in one line and
pass on its credit line. Then, if there's no style yet (`~/fempreneur-reels/style/style.json`, or
`$FEMPRENEUR_REELS_HOME/style/` when that's set, is missing), tell them the next step is building their style: type
`/fempreneur-reels:style`. Don't ask for a clip yet. If they already have a style, ask what they want to edit first.
