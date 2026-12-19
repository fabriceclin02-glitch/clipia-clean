# -*- coding: utf-8 -*-
"""Clipia Clean - moteur de nettoyage (reprendre les fonctions de Net Fab 1.0.0).

Nettoyage rapide par categories : seuls des fichiers regenerables sont
supprimes. Chaque categorie est analysable (lecture seule) puis nettoyable.
Les chemins sont resolus depuis l'environnement Windows ; en test (bac a
sable), on peut injecter un dictionnaire de racines via `racines=`.

Categories :
- temp_utilisateur   : %TEMP%
- temp_windows       : C:\\Windows\\Temp            [admin]
- cache_chrome       : cache + code cache de Chrome
- cache_edge         : cache + code cache d'Edge
- cache_firefox      : profils Firefox (cache2)
- miniatures         : cache des miniatures Explorer
- journaux           : *.log dans les dossiers temporaires et journaux Windows
- corbeille          : vidage de la corbeille (fichiers deja supprimes)
- windows_update     : C:\\Windows\\SoftwareDistribution\\Download [admin]
"""
import os, shutil, time

IS_WIN = os.name == "nt"


def _env(nom, defaut=""):
    return os.environ.get(nom, defaut)


def racines_par_defaut():
    """Retourne {cle: chemin} pour les dossiers connus du poste."""
    local = _env("LOCALAPPDATA")
    roaming = _env("APPDATA")
    windir = _env("SystemRoot", r"C:\Windows")
    r = {
        "temp_utilisateur": _env("TEMP"),
        "temp_windows": os.path.join(windir, "Temp"),
        "miniatures": os.path.join(local, "Microsoft", "Windows", "Explorer"),
        "windows_update": os.path.join(windir, "SoftwareDistribution", "Download"),
        "journaux": _env("TEMP"),
    }
    profils_chrome = os.path.join(local, "Google", "Chrome", "User Data")
    r["cache_chrome"] = profils_chrome
    profils_edge = os.path.join(local, "Microsoft", "Edge", "User Data")
    r["cache_edge"] = profils_edge
    r["cache_firefox"] = os.path.join(local, "Mozilla", "Firefox", "Profiles")
    r["_roaming"] = roaming
    return r


# Sous-dossiers de cache a l'interieur d'un profil navigateur Chromium.
_CACHE_CHROMIUM = ("Cache", "Code Cache", "GPUCache", "Service Worker\\CacheStorage")


def _cibles(cle, racines):
    """Liste des dossiers/fichiers cibles pour une categorie."""
    base = racines.get(cle, "")
    if not base:
        return []
    if cle in ("cache_chrome", "cache_edge"):
        cibles = []
        if os.path.isdir(base):
            for profil in os.listdir(base):
                p = os.path.join(base, profil)
                if os.path.isdir(p):
                    for sous in _CACHE_CHROMIUM:
                        cibles.append(os.path.join(p, *sous.split("\\")))
        return cibles
    if cle == "cache_firefox":
        cibles = []
        if os.path.isdir(base):
            for profil in os.listdir(base):
                p = os.path.join(base, profil, "cache2")
                cibles.append(p)
        return cibles
    if cle == "miniatures":
        return [base]  # filtrage par motif ci-dessous
    return [base]


_MOTIFS = {
    "miniatures": ("thumbcache_", "iconcache_"),
    "journaux": (".log", ".tmp"),
}


def _fichiers_categorie(cle, racines):
    """Genere (chemin, taille) des fichiers de la categorie, sans rien toucher."""
    mot = _MOTIFS.get(cle)
    for cible in _cibles(cle, racines):
        if os.path.isfile(cible):
            yield cible, os.path.getsize(cible)
            continue
        if not os.path.isdir(cible):
            continue
        for racine, _dirs, fichiers in os.walk(cible):
            for nom in fichiers:
                if mot:
                    bas = nom.lower()
                    if cle == "journaux" and not bas.endswith(mot):
                        continue
                    if cle == "miniatures" and not bas.startswith(mot):
                        continue
                chemin = os.path.join(racine, nom)
                try:
                    yield chemin, os.path.getsize(chemin)
                except OSError:
                    continue


CATEGORIES = [
    ("temp_utilisateur", "Fichiers temporaires utilisateur", False),
    ("temp_windows", "Fichiers temporaires Windows", True),
    ("cache_chrome", "Cache de Chrome", False),
    ("cache_edge", "Cache d'Edge", False),
    ("cache_firefox", "Cache de Firefox", False),
    ("miniatures", "Miniatures et icônes en cache", False),
    ("journaux", "Journaux (.log / .tmp)", False),
    ("windows_update", "Cache Windows Update", True),
]


def analyser(racines=None, cles=None):
    """Lecture seule : {cle: {nb, taille}} pour chaque categorie demandee."""
    racines = racines or racines_par_defaut()
    cles = cles or [c[0] for c in CATEGORIES]
    resultat = {}
    for cle in cles:
        nb, taille = 0, 0
        for _chemin, t in _fichiers_categorie(cle, racines):
            nb += 1
            taille += t
        resultat[cle] = {"nb": nb, "taille": taille}
    return resultat


def nettoyer(racines=None, cles=None, progres=None, age_min_h=0):
    """Supprime les fichiers des categories. Retourne {cle: {nb, taille, erreurs}}.

    Les fichiers verrouilles ou trop recents (age_min_h) sont laisses en place
    et comptes en erreurs/ignores, jamais forces.
    """
    racines = racines or racines_par_defaut()
    cles = cles or [c[0] for c in CATEGORIES]
    limite = time.time() - age_min_h * 3600 if age_min_h else None
    resultat = {}
    for cle in cles:
        nb, taille, erreurs = 0, 0, 0
        for chemin, t in list(_fichiers_categorie(cle, racines)):
            try:
                if limite and os.path.getmtime(chemin) > limite:
                    continue
                os.remove(chemin)
                nb += 1
                taille += t
            except OSError:
                erreurs += 1
            if progres and nb % 200 == 0:
                progres(cle, nb, taille)
        # Nettoyage des sous-dossiers devenus vides (sauf la racine elle-meme).
        for cible in _cibles(cle, racines):
            if os.path.isdir(cible):
                for racine, dirs, _f in os.walk(cible, topdown=False):
                    for d in dirs:
                        try:
                            os.rmdir(os.path.join(racine, d))
                        except OSError:
                            pass
        resultat[cle] = {"nb": nb, "taille": taille, "erreurs": erreurs}
    return resultat


def taille_humaine(octets):
    for unite in ("o", "Ko", "Mo", "Go", "To"):
        if octets < 1024:
            return "%.1f %s" % (octets, unite)
        octets /= 1024.0
    return "%.1f Po" % octets


class Journal:
    """Journal des actions, compatible Net Fab : journal.txt horodate."""

    def __init__(self, chemin=None):
        if chemin is None:
            base = _env("LOCALAPPDATA") or os.path.expanduser("~")
            dossier = os.path.join(base, "ClipiaClean")
            os.makedirs(dossier, exist_ok=True)
            chemin = os.path.join(dossier, "journal.txt")
        self.chemin = chemin

    def ecrire(self, message):
        ligne = "%s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), message)
        try:
            with open(self.chemin, "a", encoding="utf-8") as f:
                f.write(ligne)
        except OSError:
            pass
        return ligne
