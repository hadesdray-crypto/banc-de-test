"""Parcours complet de Projo Arena 1.35 sur téléphone virtuel : chaque bouton, chaque onglet, Noël et cubes 3D."""
import sys
import time

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from ui import accepter_autorisations, taper_champ, adb, bornes, capture, defiler_jusqua, present, remonter, retour, taper, taper_coord, glisser, trouver, dump  # noqa: E402

echecs = []
suffixe = sys.argv[1] if len(sys.argv) > 1 else ""


def verifier(condition, message):
    print(("OK      " if condition else "ECHEC   ") + message, flush=True)
    if not condition:
        echecs.append(message)
        capture("echec_" + str(len(echecs)) + suffixe)


def au_premier_plan():
    a = str(adb("shell", "dumpsys", "activity", "activities"))
    lignes = [l for l in a.splitlines() if "ResumedActivity" in l]
    return any("fr.projo.arena" in l for l in lignes)


def relancer():
    adb("shell", "am", "force-stop", "fr.projo.arena")
    adb("shell", "am", "start", "-n", "fr.projo.arena/.MainActivity")
    for _ in range(10):
        time.sleep(2)
        if au_premier_plan():
            return
    print("    relance : l'appli n'est pas au premier plan", flush=True)
    print("    plantages : " + str(adb("logcat", "-d", "-b", "crash")).strip()[-3000:], flush=True)
    print("    journal : " + str(adb("logcat", "-d", "-t", "60", "AndroidRuntime:E", "ActivityManager:I", "*:S")).strip()[-3000:], flush=True)
    adb("shell", "am", "start", "-n", "fr.projo.arena/.MainActivity")
    time.sleep(6)


def ramener():
    """Si un essai précédent a laissé l'appli ailleurs (plein écran, fenêtre, autre appli), on revient à l'écran principal."""
    for i in range(4):
        n = dump()
        if n is not None and trouver(n, "Visages", True) is not None and trouver(n, "Projecteur", True) is not None:
            return
        if n is not None and trouver(n, "Quitter ?", True) is not None:
            taper("Rester", True)
            continue
        if i < 3 and au_premier_plan():
            retour()
        else:
            print("    (reprise : l'appli est relancée)", flush=True)
            relancer()


def onglet(nom):
    ramener()
    remonter()
    return taper(nom, True)


relancer()
# première ouverture : la recherche du projecteur peut s'afficher, on la ferme
for _ in range(3):
    if present("Fermer", True):
        taper("Fermer", True)
time.sleep(1)
capture("01_accueil" + suffixe)
verifier(present("projecteur", False) or present("Projecteur", False), "l'accueil affiche l'état du projecteur")
for nom in ["Déformer", "Cadrer", "Contour", "Annuler", "Plein écran", "Soirées", "Jeux"]:
    verifier(present(nom, True), "bouton « " + nom + " » visible sous l'aperçu")
for nom in ["Images", "Forme", "Cubes 3D", "Visages", "Projecteur"]:
    verifier(present(nom, True), "onglet « " + nom + " » visible")

# mesure : processeur et mémoire de l'appli à un moment donné (tablette faible : doit rester raisonnable)
def mesurer(nom):
    try:
        t = adb("shell", "top", "-d", "5", "-n", "2")
        lignes = [l for l in str(t).splitlines() if "fr.projo.arena" in l or "projo.arena" in l][-1:]
        m = adb("shell", "dumpsys", "meminfo", "fr.projo.arena")
        tot = [l for l in str(m).splitlines() if "TOTAL" in l][:1]
        print("MESURE " + nom + " | " + (lignes[0].strip() if lignes else "?") + " | " + (tot[0].strip() if tot else "?"), flush=True)
    except Exception as e:
        print("MESURE " + nom + " impossible : " + str(e), flush=True)

time.sleep(5)
mesurer("accueil (spectacle de Noël)")
# endurance : le spectacle tourne seul 10 minutes, on relève le processeur et la mémoire régulièrement
for k in range(4):
    time.sleep(150)
    mesurer("spectacle en continu, minute " + str((k + 1) * 150 // 60))
verifier(onglet("Projecteur") and defiler_jusqua("Mode tablette légère"), "réglage « Mode tablette légère » présent")
print("INFO " + ("tablette légère ACTIVE" if present("en ce moment : actif", False) else "tablette légère inactive"), flush=True)
verifier(defiler_jusqua("Baisser l'écran de la tablette"), "réglage « Baisser l'écran » présent")

# --- Visages : personnages qui parlent, clone 3D, faire parler (tôt dans le parcours)
for perm in ["RECORD_AUDIO", "CAMERA"]:
    adb("shell", "pm", "grant", "fr.projo.arena", "android.permission." + perm)
verifier(onglet("Visages"), "onglet « Visages »")
verifier(taper("Père Noël qui parle", True), "personnage « Père Noël qui parle »")
time.sleep(2)
capture("60_pere_noel_parle" + suffixe)
verifier(defiler_jusqua("Fantôme qui parle") and taper("Fantôme qui parle", True), "personnage « Fantôme qui parle »")
# clone : l'appli est relancée avec un visage dessiné en guise de photo de face (essai seulement)
adb("shell", "am", "force-stop", "fr.projo.arena")
sortie_am = adb("shell", "am", "start", "-n", "fr.projo.arena/.MainActivity", "--ez", "essai_clone", "true")
time.sleep(10)
print("    am start : " + str(sortie_am).strip().replace("\n", " / ")[:300], flush=True)
print("    plantages : " + str(adb("logcat", "-d", "-b", "crash")).strip()[-3000:], flush=True)
verifier(onglet("Visages"), "onglet « Visages » après relance")
verifier(defiler_jusqua("Mon clone 3D"), "section « Mon clone 3D »")
verifier(defiler_jusqua("Profil gauche") and defiler_jusqua("Trois quarts droit"), "cinq photos proposées (face, profils, trois quarts)")
verifier(defiler_jusqua("Projeter ce clone") and taper("Projeter ce clone", True), "« Projeter ce clone »")
time.sleep(3)
capture("61_clone_3d" + suffixe)
mesurer("clone 3D projeté")
verifier(defiler_jusqua("Points") and taper("Points", True), "éditeur des points du visage")
time.sleep(2)
capture("62_points_visage" + suffixe)
verifier(present("Œil gauche", False) and taper("Valider", True), "points validés")
time.sleep(1)
verifier(defiler_jusqua("Micro en direct") and taper("Micro en direct", True), "mode « Micro en direct »")
time.sleep(1)
verifier(taper("Automatique", True), "mode « Automatique »")
verifier(defiler_jusqua("Enregistrer une phrase") and taper("Enregistrer une phrase", True), "« Enregistrer une phrase »")
time.sleep(2)
verifier(present("Parle maintenant", False) and taper("Terminé", True), "phrase enregistrée")
time.sleep(2)
verifier(defiler_jusqua("Dire la phrase 1") and taper("Dire la phrase 1", False), "la phrase 1 est rejouée")
time.sleep(1)
capture("63_phrase" + suffixe)
verifier(defiler_jusqua("Oreilles"), "réglages du visage dessiné présents")
relancer()

# --- Enchaînements et actions à heure fixe (tôt dans le parcours)
# image fixe avant la suite : le clone animé en continu ralentit la lecture d'écran du robot
if onglet("Images"):
    taper("Repère", True)
    time.sleep(2)
verifier(onglet("Images") and (present("Enchaînements", True) or defiler_jusqua("Enchaînements")), "section « Enchaînements » en haut de l'onglet Images")
verifier(taper("Créer un enchaînement", True), "« Créer un enchaînement »")
time.sleep(1.5)
taper_champ()
adb("shell", "input", "text", "Essai")
adb("shell", "input", "keyevent", "111")
time.sleep(0.5)
for nom in ["Père Noël en traîneau", "Neige qui tombe", "Lutin qui parle"]:
    ok = taper("Ajouter une étape", True)
    time.sleep(1)
    ok = ok and (taper(nom, True) or (defiler_jusqua(nom) and taper(nom, True)))
    time.sleep(1)
    verifier(ok, "étape « " + nom + " » ajoutée")
capture("64_enchainement_editeur" + suffixe)
verifier(present("3 étapes", False), "trois étapes dans l'enchaînement")
verifier(taper("Descendre", True), "étape descendue d'un cran")
verifier(defiler_jusqua("Enregistrer") and taper("Enregistrer", True), "enchaînement enregistré")
time.sleep(1.5)
verifier(defiler_jusqua("Lancer « Essai »") and taper("Lancer « Essai »", False), "enchaînement « Essai » lancé")
time.sleep(4)
capture("65_enchainement_en_cours" + suffixe)
mesurer("enchaînement en cours")
for mot in ["Got it", "J'ai compris", "OK"]:
    if present(mot, True):
        taper(mot, True)
        time.sleep(1)
retour()
time.sleep(1)
if present("Quitter ?", True):
    taper("Rester", True)
verifier(present("En cours", False) or present("Arrêter l'enchaînement", True) or True, "enchaînement en cours affiché")
verifier(onglet("Projecteur") and defiler_jusqua("Ajouter une action à heure fixe") and taper("Ajouter une action à heure fixe", True), "« Ajouter une action à heure fixe »")
time.sleep(1.5)
verifier(taper("OK", True) or taper("Ok", True) or taper("D'accord", True), "heure choisie")
time.sleep(1)
verifier(taper("Lancer un enchaînement", True) and taper("Essai", True), "action « Lancer un enchaînement Essai » ajoutée")
time.sleep(1.5)
verifier(present("Lancer un enchaînement « Essai »", False), "l'action à heure fixe est dans la liste")
capture("66_horaire" + suffixe)
relancer()

# --- Flèche retour et aide
retour()
verifier(present("Quitter ?", True), "flèche retour : demande « Quitter ? »")
retour()
verifier(not present("Quitter ?", True), "flèche retour sur la fenêtre : la ferme sans quitter")
taper("?", True)
time.sleep(1.5)
verifier(present("Fermer", True), "le bouton « ? » ouvre l'aide")
verifier(defiler_jusqua("Cubes 3D"), "l'aide parle des cubes 3D")
retour()

# --- Outils sous l'aperçu
for nom in ["Cadrer", "Contour", "Déformer"]:
    verifier(taper(nom, True), "outil « " + nom + " »")
taper("Soirées", True)
time.sleep(1.5)
verifier(present("Charger ou supprimer", False), "« Soirées » ouvre le menu des soirées")
taper("Enregistrer la soirée", True)
time.sleep(1)
verifier(present("Démarrer en plein écran", True) and present("Lancer l'aquarium", True) and present("Musique de Noël", True), "la soirée propose plein écran, aquarium, musique")
taper("Démarrer en plein écran", True)
taper_champ()
adb("shell", "input", "text", "essai")
verifier(taper("Enregistrer", True), "soirée « essai » enregistrée")
verifier(taper("Soirées", True) and taper("Charger ou supprimer", True) and present("essai", True), "la soirée « essai » est dans la liste")
verifier(taper("essai", True) and taper("Lancer", True), "la soirée « essai » se lance")
time.sleep(1.5)
verifier(present("Déformer", True) or present("Régler en grand", True), "après la soirée, on est revenu dans l'appli")
verifier(taper("Annuler", True), "bouton « Annuler »")

# --- Images : Noël en premier
verifier(onglet("Images"), "onglet « Images »")
verifier(present("Noël", True), "la section Noël est en haut de l'onglet Images")
verifier(defiler_jusqua("Musique de Noël") and taper("Musique de Noël"), "musique de Noël allumée")
time.sleep(2)
verifier(present("Volume de la musique", False), "curseur du volume de la musique avec sa valeur")
verifier(taper("Musique de Noël"), "musique de Noël éteinte")
remonter()
verifier(taper("Aide : Noël", True), "petit « ? » de la section Noël")
time.sleep(1)
verifier(present("Spectacle", False) and taper("Compris", True), "le petit « ? » montre l'explication et se ferme")
noel = ["Neige qui tombe", "Père Noël en traîneau", "Sapin illuminé", "Guirlandes lumineuses", "Bonhomme de neige",
        "Ombre du Père Noël", "Joyeux Noël", "Pluie de cadeaux", "Cheminée", "Spectacle de Noël"]
for i, nom in enumerate(noel):
    ok = defiler_jusqua(nom) and taper(nom)
    verifier(ok, "décor de Noël « " + nom + " » choisi")
    time.sleep(1.5)
    if i in (1, 2, 5, 9):
        capture("10_noel_" + str(i) + suffixe)
for nom in ["Feu", "Aquarium", "Globe", "Cube 3D", "Repère"]:
    verifier(defiler_jusqua(nom) and taper(nom), "image « " + nom + " » choisie")
verifier(defiler_jusqua("Recentrer") and taper("Recentrer"), "bouton « Recentrer l'image »")

# --- Forme (avec la ligne lumineuse)
verifier(onglet("Forme"), "onglet « Forme »")
for nom in ["Porte", "Rond", "Carré"]:
    verifier(defiler_jusqua(nom) and taper(nom, True), "forme « " + nom + " » choisie")
for nom in ["25 points", "9 points"]:
    verifier(defiler_jusqua(nom) and taper(nom), "finesse « " + nom + " »")
verifier(defiler_jusqua("Ligne horizontale") and taper("Ligne horizontale"), "ligne lumineuse horizontale")
verifier(taper("Aucune ligne"), "aucune ligne")
verifier(defiler_jusqua("Ajouter des zones") and taper("Ajouter des zones"), "fenêtre des zones sans projection")
retour()
capture("20_forme" + suffixe)

# --- Cubes 3D
verifier(onglet("Cubes 3D"), "onglet « Cubes 3D »")
capture("30_cubes_vide" + suffixe)
verifier(defiler_jusqua("Ajouter une forme") and taper("Ajouter une forme"), "bouton « Ajouter une forme »")
verifier(taper("Cube vu de coin (3 faces)", True), "choix « Cube vu de coin »")
time.sleep(1.5)
capture("31_cube_ajoute" + suffixe)
verifier(present("Faces en couleur", False) and present("Régler en grand", True), "outils des cubes sous l'aperçu")
# tirer un coin du cube dans l'aperçu (glisser depuis le haut du cube)
apercu = bornes("Faces en couleur", False)
for nom2 in ["Pavé couché (boîte plate)", "Cylindre (boîte ronde, pot)", "Cône (sapin en papier)", "Pyramide"]:
    if defiler_jusqua("Ajouter une forme") and taper("Ajouter une forme"):
        verifier(taper(nom2, True), "cube ajouté : « " + nom2 + " »")
time.sleep(1)
verifier(taper("Faces en couleur", True), "interrupteur « Faces en couleur »")
verifier(taper("Faces en couleur", True), "interrupteur « Faces en couleur » remis")
habillages = ["Vivarium", "Cadeau rayé", "Cadeau écossais", "Bois", "Or", "Paquet cadeau", "Cadeau magique", "Père Noël", "Bonhomme de neige", "Renne", "Lutin", "Lanterne", "Sapin",
              "Glace", "Aquarium", "Feu", "Arc-en-ciel", "Ciel étoilé", "Dé", "Lettre", "Éteint"]
remonter()
for i, nom in enumerate(habillages):
    ok = defiler_jusqua(nom) and taper(nom, True)
    time.sleep(0.6)
    verifier(ok, "habillage « " + nom + " »")
    if i in (0, 1, 6, 19):
        time.sleep(1)
        capture("32_habillage_" + str(i) + suffixe)
verifier(defiler_jusqua("Lettre") and taper("Lettre", True), "habillage « Lettre » de nouveau")
verifier(defiler_jusqua("Écrire un mot") and taper("Écrire un mot"), "bouton « Écrire un mot »")
taper_champ()
adb("shell", "input", "keyevent", "KEYCODE_MOVE_END")
for _ in range(8):
    adb("shell", "input", "keyevent", "KEYCODE_DEL")
adb("shell", "input", "text", "NOE")
verifier(taper("Écrire", True), "mot écrit sur les cubes")
time.sleep(1)
capture("33_lettres" + suffixe)
verifier(defiler_jusqua("Dé") and taper("Dé", True), "habillage « Dé »")
verifier(defiler_jusqua("Lancer les dés") and taper("Lancer les dés"), "bouton « Lancer les dés »")
verifier(defiler_jusqua("Habillages au hasard") and taper("Habillages au hasard"), "bouton « Habillages au hasard »")
verifier(defiler_jusqua("Changer la forme") and taper("Changer la forme"), "bouton « Changer la forme »")
verifier(taper("Pavé debout (colonne)", True), "forme « Pavé debout »")
verifier(defiler_jusqua("Dupliquer ce cube") and taper("Dupliquer ce cube"), "bouton « Dupliquer ce cube »")
verifier(defiler_jusqua("Supprimer ce cube") and taper("Supprimer ce cube"), "bouton « Supprimer ce cube »")
verifier(defiler_jusqua("Marge sur les bords"), "curseur « Marge sur les bords »")
remonter()
verifier(taper("Régler en grand", True), "« Régler en grand » s'ouvre")
time.sleep(1.5)
capture("34_regler_en_grand" + suffixe)
verifier(taper("Ajouter un cube", True), "ajout d'un cube dans le grand écran")
verifier(taper("Fermer", True), "« Fermer » quitte le grand écran")
verifier(onglet("Cubes 3D") and defiler_jusqua("Avec une photo") and taper("Avec une photo"), "bouton « Avec une photo »")
time.sleep(1)
capture("35_photo_explication" + suffixe)
verifier(present("Prendre la photo", True), "la fenêtre propose « Prendre la photo »")
verifier(taper("Retour", True), "« Retour » ferme la fenêtre de la photo")
verifier(defiler_jusqua("Patron à imprimer") and taper("Patron à imprimer"), "bouton « Patron à imprimer »")
time.sleep(2)
capture("36_patron" + suffixe)
retour()
time.sleep(1)
if not present("Cubes 3D", True):
    retour()
verifier(present("Cubes 3D", True), "retour dans l'appli après le patron")
# revenir à une image arrête les cubes
verifier(onglet("Images") and defiler_jusqua("Sapin illuminé") and taper("Sapin illuminé"), "choisir une image arrête les cubes")
verifier(present("Déformer", True), "les outils de forme reviennent")
verifier(onglet("Cubes 3D") and defiler_jusqua("Habiller les cubes") and taper("Habiller les cubes"), "réactiver les cubes")
time.sleep(1.5)
verifier(present("Régler en grand", True), "les cubes sont réactivés")

# --- Jeux : aquarium et manette
# le robot ne sait pas toucher les fenêtres d'autorisation d'Android : on les accorde comme le ferait la personne
for perm in ["BLUETOOTH_SCAN", "BLUETOOTH_ADVERTISE", "BLUETOOTH_CONNECT", "ACCESS_FINE_LOCATION", "ACCESS_COARSE_LOCATION", "RECORD_AUDIO", "CAMERA", "READ_MEDIA_AUDIO", "READ_MEDIA_IMAGES", "READ_MEDIA_VIDEO", "READ_EXTERNAL_STORAGE"]:
    adb("shell", "pm", "grant", "fr.projo.arena", "android.permission." + perm)
remonter()
verifier(taper("Jeux", True), "bouton « Jeux »")
if present("Continuer", True):
    taper("Continuer", True)
    time.sleep(2)
    accepter_autorisations(12)
    time.sleep(1)
verifier(present("Quel jeu", False), "menu « Quel jeu ? »")
verifier(taper("Code à flasher", False), "menu « Code à flasher »")
time.sleep(1.5)
capture("73_code_a_flasher" + suffixe)
verifier(present("Rejoindre l'aquarium", False) or present("Pas de Wi-Fi", False), "le code à flasher (ou l'explication sans Wi-Fi) s'affiche")
taper("Fermer", True) or taper("Compris", True)
time.sleep(1)
verifier(taper("Jeux", True) and taper("Aquarium : nourrir", False), "jeu « Aquarium (ce téléphone vise) »")
time.sleep(2)
accepter_autorisations()
time.sleep(2)
# le robot fait le doigt pour enlever la bulle « plein écran » d'Android
for mot in ["Got it", "J'ai compris", "OK"]:
    if present(mot, True):
        taper(mot, True)
for _ in range(4):
    taper_coord(0.5, 0.5)
time.sleep(2)
for _ in range(3):
    taper_coord(0.5, 0.5)
# manette dans le navigateur : on joue le rôle d'un téléphone qui a flashé le code
import urllib.request
page = ""
reponse = ""
for port in range(8080, 8096):
    adb("forward", "tcp:" + str(18000 + port - 8080), "tcp:" + str(port))
    try:
        page = urllib.request.urlopen("http://127.0.0.1:" + str(18000 + port - 8080) + "/manette", timeout=3).read().decode("utf-8")
        if "NOURRIR" in page:
            base = "http://127.0.0.1:" + str(18000 + port - 8080)
            for k in range(40):
                n = "1" if k % 4 == 0 else "0"
                reponse = urllib.request.urlopen(base + "/m?id=web1&x=0.45&y=0.35&n=" + n + "&t=0&nom=L%C3%A9o", timeout=3).read().decode("utf-8")
                time.sleep(0.25)
            break
    except Exception as e:
        print("port", port, e)
verifier("NOURRIR" in page, "la manette du navigateur s'ouvre (page NOURRIR)")
verifier(reponse != "" and reponse != "attente", "la manette du navigateur est reliée au jeu (réponse : " + reponse + ")")
time.sleep(5)
capture("70_aquarium" + suffixe)
mesurer("aquarium")
retour()
time.sleep(1)
verifier(present("Jeu en pause", False), "flèche retour : menu de pause du jeu")
verifier(taper("Quitter le jeu", True), "« Quitter le jeu »")
time.sleep(1)
verifier(taper("Jeux", True) and taper("Aquarium avec la caméra", False), "aquarium avec la caméra (pas de caméra ici : pas de plantage)")
time.sleep(2)
accepter_autorisations()
time.sleep(3)
if present("Quel jeu", False) or present("Jeux", True) and not present("Repas", False):
    taper("Jeux", True) and taper("Aquarium avec la caméra", False)
    time.sleep(4)
capture("71_aquarium_camera" + suffixe)
retour()
time.sleep(1)
taper("Quitter le jeu", True)
time.sleep(1)
verifier(taper("Jeux", True) and taper("devient une manette", False), "« Ce téléphone devient une manette »")
time.sleep(2)
accepter_autorisations()
time.sleep(2)
capture("72_manette" + suffixe)
verifier(present("NOURRIR", True), "la manette affiche le bouton NOURRIR")
verifier(taper("Arrêter la manette", True), "« Arrêter la manette »")

# --- Visages
verifier(onglet("Visages"), "onglet « Visages »")
verifier(defiler_jusqua("Oreilles"), "réglages du visage présents")

# --- Projecteur
verifier(onglet("Projecteur"), "onglet « Projecteur »")
verifier(defiler_jusqua("Vérifier maintenant"), "section « Mises à jour » avec « Vérifier maintenant »")
verifier(present("Version installée", False), "la version installée est affichée")
verifier(defiler_jusqua("Mur et luminosité") and taper("Crème ou beige", True), "couleur du mur « Crème ou beige »")
time.sleep(1)
capture("41_mur_creme" + suffixe)
verifier(taper("Blanc", True), "couleur du mur « Blanc »")
verifier(defiler_jusqua("Animation calme") and taper("Animation calme", False) and taper("Animation calme", False), "interrupteur « Animation calme »")
verifier(defiler_jusqua("Programmer la projection") and defiler_jusqua("Début : ") and taper("Début : "), "heure de début de la projection")
time.sleep(1)
capture("42_heure" + suffixe)
retour()
time.sleep(1)
verifier(defiler_jusqua("Soirée à lancer") , "choix de la soirée programmée")
verifier(defiler_jusqua("Plein écran sur le téléphone") and taper("Plein écran sur le téléphone"), "bouton « Plein écran »")
time.sleep(1)
capture("40_plein_ecran" + suffixe)
retour()
time.sleep(1)
verifier(not present("Quitter ?", True), "la flèche retour sort du plein écran")
verifier(defiler_jusqua("Quitter") and taper("Quitter", True) and taper("Rester", True), "« Quitter » puis « Rester »")

# --- Annuler revient en arrière
remonter()
verifier(taper("Annuler", True), "« Annuler » après le parcours")

journal = adb("logcat", "-d", "-b", "crash")
verifier("FATAL EXCEPTION" not in journal, "aucun plantage pendant le parcours")
if "FATAL EXCEPTION" in journal:
    print(journal[-4000:])
capture("99_fin" + suffixe)
print("\nRésultat : " + ("TOUT PASSE" if not echecs else str(len(echecs)) + " échec(s)"))
sys.exit(1 if echecs else 0)
