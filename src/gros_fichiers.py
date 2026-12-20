# -*- coding: utf-8 -*-
"""Clipia Clean - gros fichiers et anciens installateurs (fonction Net Fab).

Lecture seule : liste les fichiers au-dessus d'un seuil dans les dossiers
choisis. Rien n'est coche par defaut dans l'interface ; l'envoi en corbeille
est toujours un choix explicite de l'utilisateur.
"""
import os

SEUIL_DEFAUT = 100 * 1024 * 1024  # 100 Mo
EXT_INSTALLATEURS = (".exe", ".msi", ".msix", ".iso", ".zip", ".rar", ".7z")


def chercher(racines, seuil=SEUIL_DEFAUT, progres=None, limite=2000):
    """Retourne [{chemin, taille, installateur}] trie par taille decroissante."""
    trouves = []
    for racine in racines:
        if not racine or not os.path.isdir(racine):
            continue
        for base, _dirs, fichiers in os.walk(racine):
            for nom in fichiers:
                chemin = os.path.join(base, nom)
                try:
                    taille = os.path.getsize(chemin)
                except OSError:
                    continue
                if taille >= seuil:
                    trouves.append({
                        "chemin": chemin,
                        "taille": taille,
                        "installateur": nom.lower().endswith(EXT_INSTALLATEURS),
                    })
            if progres:
                progres("Recherche des gros fichiers…")
            if len(trouves) >= limite:  # la limite arrête toute la recherche
                break
    trouves.sort(key=lambda f: -f["taille"])
    return trouves
