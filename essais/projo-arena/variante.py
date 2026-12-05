"""Recherche de la fuite : même tablette, une seule chose change par variante. Mesure toutes les 5 minutes pendant 1 h."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui import adb  # noqa: E402

V = os.environ.get("VARIANTE", "normal")
if V == "sansprojo":
    adb("shell", "settings", "put", "global", "overlay_display_devices", "none")
    time.sleep(4)
args = ["shell", "am", "start", "-n", "fr.projo.arena/.MainActivity", "--ei", "essai_minutes", "30580"]
if V == "repere":
    args += ["--ei", "essai_image", "0"]
if V == "feu":
    args += ["--ei", "essai_image", "1"]
if V == "logiciel":
    args += ["--ei", "essai_presentation", "1"]
if V == "surface":
    args += ["--ei", "essai_presentation", "2"]
adb("shell", "am", "force-stop", "fr.projo.arena")
adb(*args)
time.sleep(60)
print("Variante : " + V, flush=True)
debut = time.time()
while time.time() - debut < 62 * 60:
    m = str(adb("shell", "dumpsys", "meminfo", "fr.projo.arena"))
    l = {}
    for ligne in m.splitlines():
        x = ligne.split()
        if ligne.strip().startswith("Native Heap") and len(x) > 8 and "Native" not in l:
            l["Native"] = (int(x[2]) // 1024, int(x[7]) // 1024)
        if ligne.strip().startswith("Dalvik Heap") and len(x) > 8 and "Dalvik" not in l:
            l["Dalvik"] = (int(x[2]) // 1024, int(x[7]) // 1024)
        if ligne.strip().startswith("TOTAL") and len(x) > 2 and "TOTAL" not in l:
            l["TOTAL"] = int(x[1]) // 1024
    print("MESURE minute %d | natif occupé %s Mo (alloué %s) | java %s Mo | total %s Mo" % (
        int((time.time() - debut) / 60), l.get("Native", ("?", "?"))[0], l.get("Native", ("?", "?"))[1],
        l.get("Dalvik", ("?", "?"))[0], l.get("TOTAL", "?")), flush=True)
    time.sleep(300)
