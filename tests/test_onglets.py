# -*- coding: utf-8 -*-
"""Audit bout-en-bout des onglets après le nettoyage (2026-12-20).

Demande de Fab : « les onglets d'après, c'est pareil » — Gros fichiers,
Registre prudent et Journal vérifiés comme les Doublons, avec des
fichiers réels et les cas qui bloquaient sous Windows.

Lancer : python tests/test_onglets.py
"""
import os, sys, tempfile

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "src"))
import gros_fichiers, registre

OK = []


def verifie(nom, condition, detail=""):
    assert condition, "ECHEC: %s %s" % (nom, detail)
    OK.append("%s %s" % (nom, detail))


def _sparse(chemin, taille):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    with open(chemin, "wb") as f:
        f.truncate(taille)
    return chemin


def main():
    sable = tempfile.mkdtemp(prefix="clipiaclean-onglets-")
    MO = 1024 * 1024
    _sparse(os.path.join(sable, "Videos", "film.mkv"), 150 * MO)
    _sparse(os.path.join(sable, "Telechargements", "setup.exe"), 120 * MO)
    _sparse(os.path.join(sable, "Docs", "petit.pdf"), 50 * MO)
    _sparse(os.path.join(sable, "Docs", "sous", "archive.zip"), 200 * MO)

    # --- Gros fichiers ---
    trouves = gros_fichiers.chercher([sable])
    noms = [os.path.basename(t["chemin"]) for t in trouves]
    verifie("gros fichiers : 3 fichiers >= 100 Mo", len(trouves) == 3, str(noms))
    verifie("gros fichiers : tri par taille décroissante",
            [t["taille"] for t in trouves] == sorted(
                (t["taille"] for t in trouves), reverse=True))
    verifie("gros fichiers : le fichier de 50 Mo est exclu",
            "petit.pdf" not in noms)
    verifie("gros fichiers : installateurs repérés (exe, zip)",
            {t["chemin"].rsplit(os.sep, 1)[-1]: t["installateur"] for t in trouves}
            == {"archive.zip": True, "film.mkv": False, "setup.exe": True})
    verifie("gros fichiers : sous-dossiers parcourus",
            "archive.zip" in noms)
    un = gros_fichiers.chercher([sable], limite=1)
    verifie("gros fichiers : la limite arrête la recherche", len(un) == 1,
            "= %d" % len(un))
    seuil = gros_fichiers.chercher([sable], seuil=160 * MO)
    verifie("gros fichiers : seuil personnalisé respecté",
            [os.path.basename(t["chemin"]) for t in seuil] == ["archive.zip"])

    # --- Registre : extraction de l'exécutable d'une entrée Run ---
    cas = [
        ('"C:\\a b\\app.exe" /x', r"C:\a b\app.exe"),                    # guillemets
        (r"C:\Program Files\App\app.exe /option",
         r"C:\Program Files\App\app.exe"),                               # espaces sans guillemets (le faux positif)
        (r"C:\Windows\System32\rundll32.exe C:\x.dll,Entree",
         r"C:\Windows\System32\rundll32.exe"),                            # rundll32
        (r"C:\App\app.exe", r"C:\App\app.exe"),                          # chemin seul
        ("", ""),                                                        # vide
        ("app.exe /x", "app.exe"),                                       # nom relatif
    ]
    for entree, attendu in cas:
        obtenu = registre.exe_de_commande(entree)
        verifie("registre exe_de_commande", obtenu == attendu,
                "%r -> %r" % (entree, obtenu))
    verifie("registre : analyse hors Windows = liste vide (pas de faux résultat)",
            registre.analyser() == [] if not registre.IS_WIN else True)
    verifie("registre : point de restauration hors Windows = refus propre",
            registre.creer_point_restauration() is False
            if not registre.IS_WIN else True)
    verifie("registre : export .reg hors Windows = None (rien n'est touché)",
            registre.exporter_reg(sable and "HKCU", "Software\\X", sable) is None
            if not registre.IS_WIN else True)

    print("=== Onglets (modules) : %d vérifications, TOUT PASSE ===" % len(OK))
    for ligne in OK:
        print("  OK -", ligne)


if __name__ == "__main__":
    main()
