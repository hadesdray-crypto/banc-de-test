"""Recherche d'une fuite de mémoire : l'appli tourne seule, on photographie sa mémoire au début et à la fin,
puis on compare les objets classe par classe."""
import os
import subprocess
import sys
import time

D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, D)
from ui import adb  # noqa: E402
import histogramme  # noqa: E402

SORTIE = os.environ.get("SORTIE", ".")
MINUTES_ESSAI = int(os.environ.get("DIAG_MINUTES", "75"))
HPROFCONV = os.path.join(os.environ.get("ANDROID_HOME", ""), "platform-tools", "hprof-conv")


def pid():
    return str(adb("shell", "pidof", "fr.projo.arena")).strip()


def photo(nom):
    p = pid()
    distant = "/data/local/tmp/" + nom + ".hprof"
    adb("shell", "rm", "-f", distant)
    print(str(adb("shell", "am", "dumpheap", p, distant)), flush=True)
    for _ in range(60):
        time.sleep(5)
        a = str(adb("shell", "ls", "-l", distant))
        b = str(adb("shell", "ls", "-l", distant))
        time.sleep(3)
        c = str(adb("shell", "ls", "-l", distant))
        if "No such" not in c and b == c and len(c) > 10:
            break
    brut = os.path.join(SORTIE, nom + "_brut.hprof")
    conv = os.path.join(SORTIE, nom + ".hprof")
    subprocess.run(["adb", "pull", distant, brut], capture_output=True)
    subprocess.run([HPROFCONV, brut, conv], capture_output=True)
    os.remove(brut)
    res = histogramme.lire(conv)
    os.remove(conv)
    return res


def memoire_detail(nom):
    m = str(adb("shell", "dumpsys", "meminfo", "fr.projo.arena"))
    with open(os.path.join(SORTIE, "meminfo_" + nom + ".txt"), "w") as f:
        f.write(m)
    lignes = [l.strip() for l in m.splitlines()
              if any(l.strip().startswith(k) for k in ("Native Heap", "Dalvik Heap", "TOTAL", "Views:", "AppContexts:", "Assets:", "Local Binders:", "Death Recipients:", "Activities:", "ViewRootImpl:"))]
    print("MEMOIRE " + nom + " | " + " || ".join(lignes), flush=True)


print(str(adb("root")), flush=True)
time.sleep(5)
subprocess.run(["adb", "wait-for-device"])
time.sleep(5)
adb("shell", "am", "force-stop", "fr.projo.arena")
adb("shell", "am", "start", "-n", "fr.projo.arena/.MainActivity", "--ei", "essai_minutes", str(30240 + 340))
time.sleep(180)
memoire_detail("debut")
avant = photo("avant")
print("photo du début prise", flush=True)
debut = time.time()
while time.time() - debut < MINUTES_ESSAI * 60:
    time.sleep(600)
    memoire_detail("minute_%d" % int((time.time() - debut) / 60))
apres = photo("apres")
memoire_detail("fin")
print("=== Ce qui a le plus grossi (Ko de plus, objets de plus, classe) ===", flush=True)
diff = []
for nom in set(avant) | set(apres):
    a = avant.get(nom, [0, 0])
    b = apres.get(nom, [0, 0])
    diff.append((b[1] - a[1], b[0] - a[0], nom, a[0], b[0]))
for d in sorted(diff, reverse=True)[:40]:
    print("%+9d Ko %+8d objets  %s  (%d -> %d)" % (d[0] // 1024, d[1], d[2], d[3], d[4]), flush=True)
print("=== Par nombre d'objets en plus ===", flush=True)
for d in sorted(diff, key=lambda x: -x[1])[:40]:
    print("%+9d Ko %+8d objets  %s  (%d -> %d)" % (d[0] // 1024, d[1], d[2], d[3], d[4]), flush=True)
print("TOTAL avant %d Ko, après %d Ko" % (sum(v[1] for v in avant.values()) // 1024, sum(v[1] for v in apres.values()) // 1024), flush=True)
