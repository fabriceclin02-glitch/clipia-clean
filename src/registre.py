# -*- coding: utf-8 -*-
"""Clipia Clean - nettoyage du registre PRUDENT (logique reprise de
Scan Clipia Wars v1.1.0, validee le 2026-12-19).

Deux seuls signalements, tous deux verifiables par l'utilisateur :
1. cle de desinstallation dont le dossier du programme n'existe plus ;
2. entree de demarrage (Run) dont le fichier cible n'existe plus.

Analyse en LECTURE SEULE par defaut. La suppression d'un element exige,
dans l'ordre :
- un point de restauration systeme cree avec succes,
- un export .reg de la cle AVANT suppression (echec d'export = on ne
  touche a rien),
- l'inscription au journal.
Aucun « nettoyage » generique du registre n'est fait.
"""
import os, subprocess, time

IS_WIN = os.name == "nt"
if IS_WIN:
    import winreg

CLES_DESINSTALL = [
    (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", "HKLM"),
    (r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall", "HKLM"),
    (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall", "HKCU"),
]
CLES_RUN = [
    (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKLM"),
    (r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run", "HKLM"),
    (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run", "HKCU"),
]


def _ruche(nom):
    return winreg.HKEY_LOCAL_MACHINE if nom == "HKLM" else winreg.HKEY_CURRENT_USER


def exe_de_commande(cmd):
    """Extrait le chemin de l'executable d'une ligne de commande Run.

    Piège réel corrigé le 2026-12-20 : sans guillemets, un chemin avec
    espaces (« C:\\Program Files\\App\\app.exe /option ») était coupé au
    premier espace -> « C:\\Program », introuvable -> l'entrée légitime
    était signalée « orpheline » à tort. On coupe donc à la fin du
    premier « .exe », qui termine le chemin dans les entrées Run.
    """
    cmd = (cmd or "").strip()
    if not cmd:
        return ""
    if cmd.startswith('"'):
        fin = cmd.find('"', 1)
        return cmd[1:fin] if fin > 0 else ""
    i = cmd.lower().find(".exe")
    if i > 0:
        return cmd[:i + 4]
    return cmd.split(" ")[0]


def analyser():
    """Lecture seule. Retourne [{id, type, detail, ruche, cle, nom}]."""
    if not IS_WIN:
        return []
    elements = []
    for sous, ruche_nom in CLES_DESINSTALL:
        try:
            with winreg.OpenKey(_ruche(ruche_nom), sous) as k:
                for i in range(winreg.QueryInfoKey(k)[0]):
                    try:
                        nom_cle = winreg.EnumKey(k, i)
                    except OSError:
                        continue
                    try:
                        with winreg.OpenKey(k, nom_cle) as sk:
                            try:
                                lieu = winreg.QueryValueEx(sk, "InstallLocation")[0]
                            except OSError:
                                lieu = ""
                            try:
                                nom_prog = winreg.QueryValueEx(sk, "DisplayName")[0]
                            except OSError:
                                nom_prog = nom_cle
                    except OSError:
                        continue
                    if lieu and not os.path.isdir(os.path.expandvars(lieu)):
                        elements.append({
                            "id": "regdes|%s|%s|%s" % (ruche_nom, sous, nom_cle),
                            "type": "Désinstallation orpheline",
                            "detail": "%s — dossier disparu : %s" % (nom_prog, lieu),
                            "ruche": ruche_nom, "cle": sous + "\\" + nom_cle, "nom": nom_cle})
        except OSError:
            continue
    for sous, ruche_nom in CLES_RUN:
        try:
            with winreg.OpenKey(_ruche(ruche_nom), sous) as k:
                for i in range(winreg.QueryInfoKey(k)[1]):
                    try:
                        nom, valeur, _type = winreg.EnumValue(k, i)
                    except OSError:
                        continue
                    exe = exe_de_commande(str(valeur))
                    if exe and not os.path.exists(os.path.expandvars(exe)):
                        elements.append({
                            "id": "regrun|%s|%s|%s" % (ruche_nom, sous, nom),
                            "type": "Démarrage orphelin",
                            "detail": "%s — fichier disparu : %s" % (nom, exe),
                            "ruche": ruche_nom, "cle": sous, "nom": nom})
        except OSError:
            continue
    return elements


def creer_point_restauration(description="Avant nettoyage Clipia Clean"):
    """Cree un point de restauration Windows. True si succes (admin requis)."""
    if not IS_WIN:
        return False
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Checkpoint-Computer -Description '%s' -RestorePointType 'MODIFY_SETTINGS'" % description],
            capture_output=True, timeout=120)
        return r.returncode == 0
    except Exception:
        return False


def exporter_reg(ruche, cle, dossier_sauvegarde):
    """Exporte une cle en .reg via reg.exe. Retourne le chemin ou None si echec."""
    if not IS_WIN:
        return None
    os.makedirs(dossier_sauvegarde, exist_ok=True)
    nom = ("%s-%s.reg" % (ruche, cle.replace("\\", "_")))[:120]
    chemin = os.path.join(dossier_sauvegarde, nom)
    try:
        r = subprocess.run(["reg", "export", "%s\\%s" % (ruche, cle), chemin, "/y"],
                           capture_output=True, timeout=60)
        if r.returncode == 0 and os.path.isfile(chemin) and os.path.getsize(chemin) > 0:
            return chemin
    except Exception:
        pass
    return None


def supprimer_element(element, dossier_sauvegarde, journal=None,
                      point_restauration_ok=False,
                      _exporter=None, _supprimer=None):
    """Supprime UN element signale, avec toutes les gardes. Retourne (ok, raison).

    Gardes, dans l'ordre : point de restauration deja cree (sinon refus),
    export .reg reussi (sinon refus, on ne touche a rien), suppression,
    journal. Les fonctions _exporter/_supprimer sont injectables pour les tests.
    """
    if not point_restauration_ok:
        return False, "Point de restauration non créé : suppression refusée."
    exporter = _exporter or exporter_reg
    sauvegarde = exporter(element["ruche"], element["cle"], dossier_sauvegarde)
    if not sauvegarde:
        return False, "Export .reg impossible : on ne touche à rien."
    if _supprimer is not None:
        ok = _supprimer(element)
    elif IS_WIN:
        ok = _supprimer_reel(element)
    else:
        ok = False
    if not ok:
        return False, "Suppression échouée (export conservé : %s)." % sauvegarde
    if journal:
        journal.ecrire("Registre : %s supprimé (%s), export : %s"
                       % (element["type"], element["detail"], sauvegarde))
    return True, "Supprimé. Export de secours : %s" % sauvegarde


def _supprimer_cle_recursive(ruche_const, chemin):
    """Supprime une clé et ses sous-clés (DeleteKey seul échoue dès
    qu'une clé de désinstallation a des sous-clés)."""
    try:
        with winreg.OpenKey(ruche_const, chemin, 0, winreg.KEY_ALL_ACCESS) as k:
            while True:
                try:
                    sous = winreg.EnumKey(k, 0)
                except OSError:
                    break
                if not _supprimer_cle_recursive(ruche_const, chemin + "\\" + sous):
                    return False
        winreg.DeleteKey(ruche_const, chemin)
        return True
    except OSError:
        return False


def _supprimer_reel(element):
    try:
        if element["type"] == "Démarrage orphelin":
            with winreg.OpenKey(_ruche(element["ruche"]), element["cle"], 0,
                                winreg.KEY_SET_VALUE) as k:
                winreg.DeleteValue(k, element["nom"])
        else:
            try:
                winreg.DeleteKey(_ruche(element["ruche"]), element["cle"])
            except OSError:
                return _supprimer_cle_recursive(_ruche(element["ruche"]),
                                                 element["cle"])
        return True
    except OSError:
        return False
