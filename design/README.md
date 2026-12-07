# Screen designs

Since 2026-12-07 the design lives in the owner's self-hosted OpenDesign
(private; the scripts read its address from `OPENDESIGN_URL` or a local `.opendesign-url`), project **Pulli Design**, with the boards in
`Pulli-App-Design/` and `Canvas.html` as the overview of every board. `design/boards/` is its backup
(refresh it with `python3 scripts/backup-opendesign.py` after every change there), and
[PULLI-DESIGN-RULES.md](PULLI-DESIGN-RULES.md) holds the rules for every design agent.

Before that it lived in Claude Design: https://claude.ai/artifact/UmB43eUd97GB4pMNNtHrzX (private to the
owner), which is kept as the earlier source.

`generate.py [existing canvas.json]` produced the first passes of artboards (`project/*.dc.html` and
`project/canvas.json`, keeping the editor's keys from the existing index when given). Output goes to
`design/project/` (git-ignored). The boards were edited by hand after pass 4, so the script is kept for
reference only and must not overwrite them.

Screens (first pass, 2026-09-27):

| Row | Screens |
|---|---|
| Connect | waiting · phone found (USB 2 speed hint) · locked / Charging only guide · another app holds the phone |
| Copy flow | choose · copying · paused (unplugged) · done (needs attention, renamed names) |
| Around the app | menu bar extra (progress bar per copy, every phone) · Settings General · Settings Advanced · log |
| Sound | interactive board: play each of the six sounds |

Pass 2 (2026-09-27): every screen in dark and light (a light row under each dark row, plus a Theme
tweak per board), themed through CSS custom properties with contrast-checked light tokens; the
Sound design board; a "Play sounds" switch in Settings.

Pass 3 (2026-09-27): native macOS 26 structure at the owner's request ("real mac native design like
sidebars, topbars, glass UI").

| Row | Screens |
|---|---|
| Connect | no phone · phone overview (storage, cable advice with time predictions, quick picks) · locked / Charging only guide · another app holds the phone |
| Copy flow | browse and choose (native table, glass bottom bar with time estimate) · copying · paused · done · history |
| Around the app | menu bar extra · Settings General · Sounds · Advanced (native Settings window with toolbar tabs) · activity log |
| Sound | interactive board: play each of the six sounds |

Pass 4 (2026-09-27): immersive style in the spirit of CleanMyMac, at the owner's request. Same
screens as pass 3. Each section has its own full-window colour scene (teal phone, blue copying,
amber paused, green done, violet history). The labelled sidebar appears on the welcome screen
only and folds into an icon rail elsewhere. The screens use glossy artwork drawn in SVG by
`generate.py`, frosted panels and cards, and one round glowing action button. Pass 3 (native
toolbar) is in git history if needed.
