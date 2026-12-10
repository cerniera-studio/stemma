#!/usr/bin/env bash
# The four shapes of the phone. The Fold's glass in dp: cover 411 x 960, main 859 x 896. The
# emulator can't go past 1920 px, so densities are lowered to keep the dp. Landscape is the same
# glass turned (user_rotation). In every shape the tally, Send the list and the first app must be
# in view at rest; upright cover is one column, every other shape two panes.
PKG=com.cerniera.stemma

adb shell settings put system accelerometer_rotation 0

shape() { adb shell wm density "$2"; adb shell wm size "$1"; adb shell settings put system user_rotation "$3"; sleep 3; }

check() {
  sleep 2
  for try in 1 2 3 4 5 6; do
    json=$(adb shell run-as $PKG cat files/layout.json 2>/dev/null)
    [ -n "$json" ] && break; sleep 1
  done
  python3 - "$1" "$json" <<'PY'
import sys, json
name = sys.argv[1]
try:
    d = json.loads(sys.argv[2])
except Exception:
    print(f"::error::{name}: no layout recorded"); sys.exit(0)
vw, vh = d["view"]; il, it, ir, ib = d["insets"]; ox, oy = d["origin"]
bad, seen = [], []
for k in ("summary", "send", "firstIcon"):
    if k not in d["parts"]: bad.append(f"{k} not laid out"); continue
    l, t, r, b = d["parts"][k]
    l -= ox; r -= ox; t -= oy; b -= oy
    if l < 0 or t < 0 or r > vw or b > vh - ib + 1: bad.append(f"{k} at {[l, t, r, b]} leaves the view {vw}x{vh} (bottom bar {ib})")
    else: seen.append(k)
want_wide = name != "cover-portrait"
if d["wide"] != want_wide: bad.append("one column" if want_wide else "two panes")
print(("::error::" if bad else "::notice::") + f"{name} ({'two panes' if d['wide'] else 'one column'}): " + ("; ".join(bad) if bad else ", ".join(seen) + f" in view {vw}x{vh}"))
PY
}

for s in "cover-portrait 823x1920 320 0" "cover-landscape 823x1920 320 1" "main-portrait 1503x1568 280 0" "main-landscape 1503x1568 280 1"; do
  set -- $s
  name=$1
  shape "$2" "$3" "$4"
  adb shell run-as $PKG rm -f files/layout.json
  adb shell am force-stop $PKG
  adb shell am start -W -n $PKG/.MainActivity >/dev/null; sleep 5
  adb exec-out screencap -p > "shot-shape-$name.png"
  check "$name" | tee -a shapes.txt
done

adb shell settings put system user_rotation 0
adb shell wm size reset; adb shell wm density reset
sleep 3
