"""Endurance : Projo Arena tourne seule pendant des heures, horloge avancée de 3 semaines.
On relève le processeur (sur 60 s), la mémoire, et on vérifie que l'animation bouge toujours."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ui import adb, capture  # noqa: E402

DUREE_H = float(os.environ.get("ENDURANCE_HEURES", "4.5"))
# 21 jours + 340 minutes : l'horloge interne de l'appli repart à zéro environ 20 minutes après le début
MINUTES = 30240 + 340
SORTIE = os.environ.get("SORTIE", ".")


def pid():
    return str(adb("shell", "pidof", "fr.projo.arena")).strip()


def ticks(p):
    try:
        champs = str(adb("shell", "cat", "/proc/" + p + "/stat")).split(")")[-1].split()
        return int(champs[11]) + int(champs[12])
    except Exception:
        return -1


def memoire():
    m = str(adb("shell", "dumpsys", "meminfo", "fr.projo.arena"))
    tot = [l.split() for l in m.splitlines() if l.strip().startswith("TOTAL")]
    if not tot:
        return "?"
    t = tot[0]
    # TOTAL  Pss  PrivDirty PrivClean SwapDirty HeapSize HeapAlloc HeapFree
    return "occupée %s Mo, tas %s Mo" % (int(t[1]) // 1024, int(t[6]) // 1024 if len(t) > 6 else "?")


def bouge():
    """Deux captures à une seconde d'écart : l'image doit changer."""
    from PIL import Image, ImageChops
    a = os.path.join(SORTIE, "_a.png")
    b = os.path.join(SORTIE, "_b.png")
    os.system("adb exec-out screencap -p > " + a)
    time.sleep(1)
    os.system("adb exec-out screencap -p > " + b)
    try:
        ia = Image.open(a).convert("L")
        ib = Image.open(b).convert("L")
        d = ImageChops.difference(ia, ib).getbbox()
        return d is not None
    except Exception:
        return None


adb("logcat", "-c")
adb("shell", "am", "force-stop", "fr.projo.arena")
adb("shell", "am", "start", "-n", "fr.projo.arena/.MainActivity", "--ei", "essai_minutes", str(MINUTES))
time.sleep(25)
p0 = pid()
print("Endurance : %.1f h, horloge de l'appli avancée de 21 jours, appli n°%s" % (DUREE_H, p0), flush=True)
capture("e00_debut")
debut = time.time()
echecs = 0
k = 0
pires = 0.0
while time.time() - debut < DUREE_H * 3600:
    p = pid()
    if p != p0:
        print("ECHEC   l'appli a été relancée ou fermée (avant %s, maintenant %s)" % (p0, p), flush=True)
        echecs += 1
        p0 = p
    t1 = ticks(p)
    time.sleep(60)
    t2 = ticks(p)
    cpu = (t2 - t1) / 60.0 if t1 >= 0 and t2 >= 0 else -1  # 100 ticks par seconde -> pourcentage d'un cœur
    pires = max(pires, cpu)
    mv = bouge()
    minute = int((time.time() - debut) / 60)
    print("MESURE minute %d | processeur %.0f %% d'un cœur | %s | image qui bouge : %s"
          % (minute, cpu, memoire(), {True: "oui", False: "NON", None: "?"}[mv]), flush=True)
    if mv is False:
        echecs += 1
        capture("e_figee_%d" % minute)
    if k % 6 == 0:
        capture("e%02d_minute_%d" % (k, minute))
    k += 1
    time.sleep(max(0, 540 - 2))

cr = str(adb("logcat", "-d", "-b", "crash"))
if "fr.projo.arena" in cr:
    print("ECHEC   plantage pendant l'endurance :\n" + cr[-3000:], flush=True)
    echecs += 1
else:
    print("OK      aucun plantage pendant l'endurance", flush=True)
capture("e99_fin")
print("OK      endurance terminée" if echecs == 0 else "ECHEC   endurance : %d problème(s)" % echecs, flush=True)
print("Processeur au pire : %.0f %% d'un cœur" % pires, flush=True)
