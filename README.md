# Stemma

Cerniera's icon style for every app on the Galaxy Z Fold, as an icon pack, in place of the
"10:54" pack. *Stemma*: a family's coat of arms.

![Every icon in the pack](preview.png)

- **One hand.** Every icon is the family's: the smoked green-black tile, ivory line work, at most
  one element in champagne. Cerniera's own apps keep the icons they have (copied into `family/`).
- **Other makers' apps** get a glyph for what they do, never the maker's logo. Apps that share a
  job (banks, cards, wallets, music players) wear the job's drawing with a gold initial set in Jost,
  the Kit's own face, as their one champagne element: Halifax is a portico with an H on its front.
- **Not drawn yet:** the app's own icon, set on the family tile at 60%.
- **The app** shows every app on the phone as the pack dresses it, counts how many are drawn, and
  sends the list of the rest (with each app's exact door) so the next glyphs can be drawn.
- **Works with** any launcher that reads standard (ADW) icon packs: Smart Launcher, and Cerniera's
  own Fold Taskbar and Fold Widgets.

## Drawing more

Everything is made by `tools/stemma.py`: the glyph library, the family list and the apps with their
doors. Change it there, run `python3 tools/stemma.py` (needs `svgpathtools`, `fonttools` and `cairosvg`), and
commit the files it writes. CI runs it with `--check` and fails if anything is stale or a glyph
leaves the 21–87 safe zone.

Builds on `main` publish a release with `Stemma.apk`; other branches publish a pre-release.
