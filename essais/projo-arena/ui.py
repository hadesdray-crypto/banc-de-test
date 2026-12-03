"""Petits outils pour piloter l'appli sur un téléphone virtuel, comme le ferait une personne."""
import re
import subprocess
import time
import xml.etree.ElementTree as ET


def adb(*args):
    r = subprocess.run(["adb"] + list(args), capture_output=True, text=True)
    return r.stdout


def taille_ecran():
    m = re.search(r"(\d+)x(\d+)", adb("shell", "wm", "size"))
    return (int(m.group(1)), int(m.group(2))) if m else (1080, 2400)


def dump():
    # l'aperçu animé empêche parfois le robot de lire l'écran du premier coup : on réessaie
    for essai in range(6):
        adb("shell", "rm", "-f", "/sdcard/ui.xml")
        sortie = adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
        texte = adb("exec-out", "cat", "/sdcard/ui.xml")
        try:
            return ET.fromstring(texte[texte.index("<"):])
        except Exception:
            print("    (lecture de l'écran ratée : " + str(sortie).strip()[:120] + ")", flush=True)
            time.sleep(1.5)
    return None


def centre(bounds):
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
    x1, y1, x2, y2 = map(int, m.groups())
    return (x1 + x2) // 2, (y1 + y2) // 2


def trouver(racine, texte, exact=False):
    if racine is None:
        return None
    for n in racine.iter("node"):
        for t in (n.get("text") or "", n.get("content-desc") or ""):
            if t and ((t.lower() == texte.lower()) if exact else (texte.lower() in t.lower())):
                return n
    return None


def present(texte, exact=False, essais=3):
    for i in range(essais):
        if trouver(dump(), texte, exact) is not None:
            return True
        if i < essais - 1:
            time.sleep(0.9)
    return False


def taper(texte, exact=False):
    n = trouver(dump(), texte, exact)
    for _ in range(2):
        if n is not None:
            break
        time.sleep(0.9)
        n = trouver(dump(), texte, exact)
    if n is None:
        return False
    x, y = centre(n.get("bounds"))
    adb("shell", "input", "tap", str(x), str(y))
    time.sleep(1.2)
    return True


def retour():
    adb("shell", "input", "keyevent", "4")
    time.sleep(1.2)


def defiler_jusqua(texte, essais=28):
    """Cherche le texte dans la page : d'abord là où on est, puis depuis le haut en descendant doucement."""
    l, h = taille_ecran()
    if present(texte):
        return True
    for _ in range(4):
        adb("shell", "input", "swipe", str(bord_x(l, h)), str(int(h * 0.62)), str(bord_x(l, h)), str(int(h * 0.92)), "250")
    time.sleep(1.5)
    for _ in range(essais):
        if present(texte):
            return True
        # glissement lent : pas d'élan, la page s'arrête net (sinon le toucher suivant ne ferait que l'arrêter)
        adb("shell", "input", "swipe", str(bord_x(l, h)), str(int(h * 0.88)), str(bord_x(l, h)), str(int(h * 0.68)), "900")
        time.sleep(1.2)
    return present(texte)


def bord_x(l, h):
    """Abscisse d'un glissement dans la marge de la page de réglages (jamais sur l'aperçu)."""
    return int(l * 0.605) if l > h else int(l * 0.03)


def remonter():
    l, h = taille_ecran()
    for _ in range(6):
        adb("shell", "input", "swipe", str(bord_x(l, h)), str(int(h * 0.58)), str(bord_x(l, h)), str(int(h * 0.95)), "250")
    time.sleep(0.8)


def capture(nom):
    """Capture d'écran rangée dans le dossier des résultats."""
    import os
    dossier = os.environ.get("SORTIE", "captures")
    adb("shell", "cmd", "statusbar", "collapse")
    time.sleep(0.5)
    os.makedirs(dossier, exist_ok=True)
    r = subprocess.run(["adb", "exec-out", "screencap", "-p"], capture_output=True)
    with open(os.path.join(dossier, nom + ".png"), "wb") as f:
        f.write(r.stdout)


def taper_coord(fx, fy):
    """Touche un point de l'écran donné en fractions (0 à 1)."""
    l, h = taille_ecran()
    adb("shell", "input", "tap", str(int(l * fx)), str(int(h * fy)))
    time.sleep(1.0)


def glisser(x1, y1, x2, y2, ms=600):
    adb("shell", "input", "swipe", str(int(x1)), str(int(y1)), str(int(x2)), str(int(y2)), str(ms))
    time.sleep(0.8)


def bornes(texte, exact=False):
    n = trouver(dump(), texte, exact)
    if n is None:
        return None
    m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", n.get("bounds"))
    return tuple(map(int, m.groups()))


def taper_champ():
    """Touche la zone de saisie de la fenêtre ouverte."""
    r = dump()
    if r is None:
        return False
    for n in r.iter("node"):
        if n.get("class") == "android.widget.EditText":
            x, y = centre(n.get("bounds"))
            adb("shell", "input", "tap", str(x), str(y))
            time.sleep(0.8)
            return True
    return False


def accepter_autorisations(essais=8):
    """Accepte les fenêtres d'autorisation d'Android (en anglais ou en français)."""
    vides = 0
    for _ in range(essais):
        r = dump()
        if r is None:
            vides += 1
            if vides > 4:
                return
            time.sleep(1)
            continue
        n = None
        for mot in ["While using the app", "Pendant l'utilisation", "Allow", "Autoriser", "ALLOW", "AUTORISER", "Only this time"]:
            n = trouver(r, mot, False)
            if n is not None and "Don" not in (n.get("text") or "") and "Ne pas" not in (n.get("text") or ""):
                break
            n = None
        if n is None:
            return
        x, y = centre(n.get("bounds"))
        adb("shell", "input", "tap", str(x), str(y))
        time.sleep(1.2)
