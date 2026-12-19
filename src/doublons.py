# -*- coding: utf-8 -*-
"""Clipia Clean - doublons par CONTENU (logique reprise de Scan Clipia Wars v1.1.0).

Deux fichiers ne sont declares doublons que si leur empreinte SHA-256
complete est identique : regroupement par taille, empreinte partielle,
puis empreinte complete pour conclure. Le nom ne compte jamais.
Recherche en lecture seule ; l'envoi en corbeille passe par corbeille.py,
apres choix explicite de l'utilisateur, et jamais toutes les copies d'un
groupe (une copie est toujours conservee).
"""
import hashlib, os

TAILLE_MIN = 1024 * 1024  # 1 Mo par defaut ; reglable dans l'interface
MAX_FICHIERS = 400000


def _empreinte(chemin, limite=None):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        if limite:
            h.update(f.read(limite))
        else:
            for bloc in iter(lambda: f.read(1024 * 1024), b""):
                h.update(bloc)
    return h.hexdigest()


def chercher(racines, progres=None, taille_min=TAILLE_MIN):
    """Retourne [{taille, fichiers, recuperable}] trie par gain decroissant."""
    par_taille = {}
    compteur = [0]

    def cb(chemin, taille):
        if taille >= taille_min:
            par_taille.setdefault(taille, []).append(chemin)

    for racine in racines:
        if not racine or not os.path.isdir(racine):
            continue
        pile = [racine]
        while pile:
            courant = pile.pop()
            try:
                entrees = list(os.scandir(courant))
            except OSError:
                continue
            for entree in entrees:
                try:
                    if entree.is_symlink():
                        continue
                    if entree.is_dir(follow_symlinks=False):
                        pile.append(entree.path)
                    elif entree.is_file(follow_symlinks=False):
                        compteur[0] += 1
                        if compteur[0] > MAX_FICHIERS:
                            break
                        cb(entree.path, entree.stat(follow_symlinks=False).st_size)
                except OSError:
                    continue
        if progres:
            progres("Inventaire : %d fichiers vus" % compteur[0])

    groupes = []
    candidats = {t: f for t, f in par_taille.items() if len(f) > 1}
    for taille, fichiers in candidats.items():
        partielles = {}
        for chemin in fichiers:
            try:
                partielles.setdefault(_empreinte(chemin, 65536), []).append(chemin)
            except OSError:
                continue
        for fichiers2 in partielles.values():
            if len(fichiers2) < 2:
                continue
            completes = {}
            for chemin in fichiers2:
                try:
                    completes.setdefault(_empreinte(chemin), []).append(chemin)
                except OSError:
                    continue
            for fichiers3 in completes.values():
                if len(fichiers3) > 1:
                    groupes.append({
                        "taille": taille,
                        "fichiers": sorted(fichiers3),
                        "recuperable": taille * (len(fichiers3) - 1),
                    })
        if progres:
            progres("Analyse des empreintes…")
    groupes.sort(key=lambda g: -g["recuperable"])
    return groupes
