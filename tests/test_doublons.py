# -*- coding: utf-8 -*-
"""Vérification bout-en-bout de la réparation des doublons (2026-12-20).

Cas réels demandés par Fab : même contenu avec des noms différents, même
nom dans des dossiers différents, petits fichiers, et fichiers de même
taille mais de contenu différent (à ne JAMAIS regrouper). Teste le module
de Clipia Clean ET celui de Scan Clipia Wars (même réparation).

Lancer : python tests/test_doublons.py
"""
import os, sys, tempfile, time

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "src"))
import doublons as doublons_clean

# Les deux modules portent le même nom : on charge Wars séparément.
import importlib.util
spec = importlib.util.spec_from_file_location(
    "doublons_wars", os.path.normpath(os.path.join(
        ICI, "..", "..", "scan-clipia-wars", "app", "doublons.py")))
doublons_wars = importlib.util.module_from_spec(spec)
spec.loader.exec_module(doublons_wars)

OK = []


def verifie(nom, condition, detail=""):
    assert condition, "ECHEC: %s %s" % (nom, detail)
    OK.append("%s %s" % (nom, detail))


def _fichier(chemin, contenu, age_secondes=0):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "wb") as f:
        f.write(contenu)
    if age_secondes:
        t = time.time() - age_secondes
        os.utime(chemin, (t, t))
    return chemin


def construire_arbre(sable):
    gros = b"G" * 150000          # 150 Ko : au-dessus du seuil Net Fab (100 Ko)
    petit = b"P" * 2000           # 2 Ko : invisible avec les anciens seuils
    autre = b"A" * 150000         # même taille que gros, contenu différent
    # Groupe 1 : même contenu, noms différents + même nom autre dossier.
    _fichier(os.path.join(sable, "Photos", "photo.jpg"), gros, age_secondes=90000)
    _fichier(os.path.join(sable, "Photos", "photo - Copie.jpg"), gros, age_secondes=100)
    _fichier(os.path.join(sable, "Sauvegarde", "photo.jpg"), gros, age_secondes=50000)
    # Groupe 2 : petits fichiers identiques.
    _fichier(os.path.join(sable, "Docs", "notes.txt"), petit)
    _fichier(os.path.join(sable, "Telechargements", "notes-copie.txt"), petit)
    # Piège : même taille, contenu différent -> aucun groupe.
    _fichier(os.path.join(sable, "Photos", "autre.jpg"), autre)
    _fichier(os.path.join(sable, "Docs", "unique.bin"), b"U" * 5000)


def controle(module, nom_module, sable, seuil_kwargs):
    groupes = module.chercher([sable], **seuil_kwargs)
    par_taille = {g["taille"]: g for g in groupes}
    verifie("%s : groupe des 150 Ko trouvé" % nom_module, 150000 in par_taille)
    g1 = par_taille[150000]
    verifie("%s : groupe 1 = 3 fichiers" % nom_module, len(g1["fichiers"]) == 3,
            "= %d" % len(g1["fichiers"]))
    verifie("%s : copie conservée = l'original le plus ancien" % nom_module,
            g1["fichiers"][0].endswith(os.path.join("Photos", "photo.jpg")),
            "-> %s" % g1["fichiers"][0])
    verifie("%s : la « Copie » n'est jamais conservée" % nom_module,
            "Copie" not in os.path.basename(g1["fichiers"][0]))
    verifie("%s : récupérable = 2 × 150 Ko" % nom_module,
            g1["recuperable"] == 300000)
    verifie("%s : même taille / contenu différent ignoré" % nom_module,
            all(len(g["fichiers"]) < 4 for g in groupes)
            and not any("autre.jpg" in f for g in groupes for f in g["fichiers"]))
    return groupes


def main():
    sable = tempfile.mkdtemp(prefix="clipiaclean-doublons-")
    construire_arbre(sable)

    # Clipia Clean, seuil 0 (réglage interface au minimum) : tout trouvé.
    groupes = controle(doublons_clean, "Clipia Clean (seuil 0)", sable,
                       {"taille_min": 0})
    verifie("Clipia Clean (seuil 0) : groupe des petits fichiers trouvé",
            any(g["taille"] == 2000 for g in groupes))
    # Clipia Clean, seuil par défaut (100 Ko, comme Net Fab).
    groupes = controle(doublons_clean, "Clipia Clean (défaut 100 Ko)", sable, {})
    verifie("Clipia Clean (défaut) : petits fichiers sous le seuil, normal",
            all(g["taille"] >= 100 * 1024 for g in groupes))
    # Scan Clipia Wars, appel réel de son serveur : aucun seuil passé.
    controle(doublons_wars, "Scan Clipia Wars (appel réel)", sable, {})

    print("=== Doublons réparés : %d vérifications, TOUT PASSE ===" % len(OK))
    for ligne in OK:
        print("  OK -", ligne)


if __name__ == "__main__":
    main()
