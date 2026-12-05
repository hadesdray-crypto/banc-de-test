#!/bin/bash
# Projo Arena sur téléphone virtuel : projecteur simulé, parcours complet, grande police, paysage, gestes au hasard.
set -u
APK="$1"
export SORTIE="$2"
mkdir -p "$SORTIE"
D=$(dirname "$0")
CODE=0
adb install -r "$APK" > "$SORTIE/installation.txt" 2>&1 || { echo "ECHEC installation"; cat "$SORTIE/installation.txt"; exit 1; }
{ adb shell getprop ro.build.version.release; adb shell getprop ro.product.model; adb shell wm size; } > "$SORTIE/appareil.txt"
adb shell pm grant fr.projo.arena android.permission.CAMERA 2>/dev/null
# deuxième écran simulé (comme un projecteur branché)
adb shell settings put global overlay_display_devices "1280x720/213"
sleep 4
if [ -n "${VARIANTE:-}" ]; then
  echo "=== Variante $VARIANTE ==="
  python3 "$D/variante.py" 2>&1 | tee "$SORTIE/variante.txt"
  exit 0
fi
if [ -f "$D/DIAGNOSTIC" ]; then
  echo "=== Diagnostic mémoire ==="
  python3 "$D/diagnostic.py" 2>&1 | tee "$SORTIE/diagnostic.txt"
  exit 0
fi
if [ -f "$D/ENDURANCE" ]; then
  echo "=== Endurance ==="
  python3 "$D/endurance.py" | tee "$SORTIE/endurance.txt"
  exit 0
fi
adb logcat -c
echo "=== Parcours (police normale) ==="
python3 "$D/scenario.py" "" | tee "$SORTIE/parcours-normal.txt"
[ "${PIPESTATUS[0]}" -eq 0 ] || CODE=1
adb logcat -d -s ProjoArena:I > "$SORTIE/projecteur.txt"
grep -q "projection affichée" "$SORTIE/projecteur.txt" && echo "OK      le projecteur simulé reçoit l'image" || { echo "ECHEC   le projecteur simulé ne reçoit pas l'image"; CODE=1; }

echo "=== Paysage ==="
adb shell settings put system accelerometer_rotation 0
adb shell settings put system user_rotation 1
sleep 3
adb shell am force-stop fr.projo.arena
adb shell am start -W -n fr.projo.arena/.MainActivity
sleep 4
python3 -c "import sys; sys.path.insert(0,'$D'); from ui import capture; capture('50_paysage')"
adb shell settings put system user_rotation 0
sleep 2

echo "=== Police 200 % ==="
adb shell settings put system font_scale 2.0
sleep 2
adb shell am force-stop fr.projo.arena
adb shell am start -W -n fr.projo.arena/.MainActivity
sleep 4
python3 -c "import sys; sys.path.insert(0,'$D'); from ui import capture; capture('60_police200')"
adb shell settings put system font_scale 1.0

echo "=== Gestes au hasard ==="
adb logcat -c
adb shell am force-stop fr.projo.arena
adb shell am start -W -n fr.projo.arena/.MainActivity
sleep 3
adb shell monkey -p fr.projo.arena --throttle 100 --pct-syskeys 0 --pct-appswitch 0 -s 21 1500 > "$SORTIE/gestes-au-hasard.txt" 2>&1
adb logcat -d -b crash > "$SORTIE/plantages.txt"
if grep -q "FATAL EXCEPTION" "$SORTIE/plantages.txt"; then echo "ECHEC   plantage pendant les gestes au hasard"; CODE=1; else echo "OK      aucun plantage pendant 1500 gestes au hasard"; fi

echo "=== Projecteur débranché ==="
adb shell am force-stop fr.projo.arena
adb shell am start -W -n fr.projo.arena/.MainActivity
sleep 3
adb shell settings put global overlay_display_devices none
sleep 3
adb logcat -d -b crash > "$SORTIE/plantages2.txt"
if grep -q "FATAL EXCEPTION" "$SORTIE/plantages2.txt"; then echo "ECHEC   plantage au débranchement"; CODE=1; else echo "OK      pas de plantage au débranchement"; fi
echo "CODE=$CODE" > "$SORTIE/code.txt"
exit 0
