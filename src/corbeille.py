# -*- coding: utf-8 -*-
"""Clipia Clean - envoi en Corbeille (jamais de suppression directe pour les
doublons et gros fichiers choisis par l'utilisateur).

Windows : SHFileOperationW avec FO_DELETE + FOF_ALLOWUNDO (vrai corbeille).
Hors Windows (tests, bac a sable) : deplacement dans un dossier
« Corbeille-ClipiaClean » sous le dossier de donnees, avec suffixe anti-collision.
"""
import os, shutil, time

IS_WIN = os.name == "nt"


def _corbeille_sandbox():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    dossier = os.path.join(base, "ClipiaClean", "Corbeille-ClipiaClean")
    os.makedirs(dossier, exist_ok=True)
    return dossier


def envoyer(chemin):
    """Envoie un fichier dans la corbeille. Retourne True si reussi."""
    if not os.path.exists(chemin):
        return False
    if IS_WIN:
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT),
                        ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                        ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                        ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]

        FO_DELETE, FOF_ALLOWUNDO, FOF_NOCONFIRMATION = 3, 0x40, 0x10
        op = SHFILEOPSTRUCTW(None, FO_DELETE, os.path.abspath(chemin) + "\x00\x00",
                             None, FOF_ALLOWUNDO | FOF_NOCONFIRMATION, False, None, None)
        return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0
    dest = os.path.join(_corbeille_sandbox(), os.path.basename(chemin))
    if os.path.exists(dest):
        nom, ext = os.path.splitext(os.path.basename(chemin))
        dest = os.path.join(_corbeille_sandbox(),
                            "%s-%d%s" % (nom, int(time.time() * 1000), ext))
    shutil.move(chemin, dest)
    return True
