# Clipia Clean — dépôt de fabrication

Le petit nettoyeur Windows de **Clipia Studio** (esprit Net Fab, habillage
Clipia : noir profond, violet, cyan, orange, sphère qui scanne en RGB).

**Design v1.2.0 (2026-12-20)** : nouveau logo Clipia Clean — sphère
dégradée violet/cyan, anneau orbital orange et grand C blanc — placé au
centre de l'écran d'accueil, en icône de l'exécutable et dans
l'installateur. Le moteur de nettoyage est strictement inchangé : seule
la présentation a été renforcée pour donner un vrai logiciel vendable.

Ce dépôt ne sert qu'à une chose : **fabriquer automatiquement le vrai
installateur Windows** `Setup-ClipiaClean.exe`, sur une machine Windows
propre (GitHub Actions), au lieu de compiler sur un poste déjà équipé
d'autres versions de Python — c'est ce qui avait cassé la v1.0.0
(« ordinal 380 introuvable », exécutable de 300 Ko).

## Ce que produit la fabrication

Un seul fichier : **`Setup-ClipiaClean.exe`**, avec le logo Clipia Clean
comme icône. À l'installation, on coche ses options (raccourci Bureau,
raccourci menu Démarrer, lancer à la fin) — et c'est tout. L'application
installée est **autonome** : un vrai `ClipiaClean.exe` compilé, aucun
Python à installer, aucun fichier source visible.

## L'UNIQUE action à faire (Fab)

Publier ce dossier sur GitHub, dans un dépôt nommé **`clipia-clean`**
(par exemple avec GitHub Desktop : *Add local repository* → choisir ce
dossier → *Publish repository*). Ensuite, tout est automatique :

1. À chaque envoi (push), l'onglet **Actions** du dépôt lance la
   fabrication (Python 3.12 épinglé + PyInstaller 6 + NSIS, sur Windows).
2. Quand le voyant est vert, en bas de la page du run : **Artifacts →
   Setup-ClipiaClean** à télécharger. C'est l'installateur à distribuer.

## Contenu

- `src/` — le programme (Python/Tkinter, bibliothèque standard uniquement)
- `tests/` — 23 vérifications (`python tests/test_clipia_clean.py`) + 20 contrôles doublons (`python tests/test_doublons.py`) + 16 contrôles onglets (`python tests/test_onglets.py`)
- `ClipiaClean.spec` — recette PyInstaller 6 (mode dossier, sans UPX, icône intégrée)
- `installer/Setup-ClipiaClean.nsi` — recette de l'installateur NSIS
- `.github/workflows/build.yml` — la fabrication automatique
- `app/clipiaclean.ico` — le logo (icône multi-tailles)
- `app/logo-clipia-clean*.png` — le logo central de l'interface
- `app/installateur-*.bmp` — visuels Clipia Clean de l'assistant NSIS
- `app/creer-logo.py` — générateur reproductible du logo et de ses déclinaisons
- `build_windows.bat` — compilation locale de secours (poste Windows)
- `ancien-powershell/` — la toute première version (PowerShell), archivée,
  **ne fait plus partie du produit**
