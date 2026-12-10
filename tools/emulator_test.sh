#!/usr/bin/env bash
# Run by the emulator job: Stemma is found as an icon pack, counts the emulator's own apps (its
# Settings is drawn: an exact door), opens an app's sheet, then walks all four shapes. Fails on a
# crash, or if launchers couldn't find the pack.
set -x
PKG=com.cerniera.stemma
source tools/emu.sh

adb install -r Stemma.apk
adb logcat -c

start() { adb shell am force-stop $PKG; adb shell am start -W -n $PKG/.MainActivity >/dev/null; sleep 5; }

# Launchers look for packs by these actions; each must find Stemma
for a in org.adw.launcher.THEMES ginlemon.smartlauncher.THEMES com.novalauncher.THEME; do
  if adb shell cmd package query-activities -a $a | grep -q "$PKG"; then echo "::notice::$a finds Stemma" | tee -a shapes.txt
  else echo "::error::$a doesn't find Stemma" | tee -a shapes.txt; fi
done

start
shot apps
json=$(adb shell run-as $PKG cat files/layout.json)
python3 - "$json" <<'PY' | tee -a shapes.txt
import sys, json
d = json.loads(sys.argv[1]); drawn, changed, tile = d["counts"]
print(f"::notice::Emulator: {drawn} drawn, {changed} door changed, {tile} on the tile")
if not any(k.startswith("com.android.settings/") for k in d["drawn"]): print("::error::the emulator's Settings isn't counted as drawn")
PY
tap_text "Settings"; sleep 2; shot sheet
adb shell input keyevent KEYCODE_BACK; sleep 1
tap_text "To draw"; sleep 2; shot to-draw
tap_text "How it works"; sleep 2; shot how

bash tools/shapes.sh

start
adb logcat -d > app-log.txt
if crashed; then echo "::error::Stemma crashed"; exit 1; fi
if grep -q "::error::" shapes.txt; then exit 1; fi
