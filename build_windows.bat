@echo off
REM ============================================================
REM  Clipia Clean v1.2.0 - compilation Windows (PyInstaller 6)
REM  (La fabrication de reference reste GitHub Actions : voir README.md.
REM   Ce script est le secours local, sur un poste Windows.)
REM  Prerequis : Python 3.11+ 64 bits installe (python.org,
REM  cocher "Add python.exe to PATH" a l'installation).
REM  Resultat : dossier dist\ClipiaClean\ (exe + DLL cote a cote).
REM ============================================================
setlocal EnableDelayedExpansion
cd /d %~dp0

echo [1/5] Verification de Python...
python --version 2>nul
if errorlevel 1 (
  echo.
  echo ERREUR : Python est introuvable. Installe Python 3.11+ depuis
  echo https://www.python.org/downloads/ en cochant "Add python.exe to PATH",
  echo puis relance ce script.
  pause
  exit /b 1
)
REM Python doit etre en 64 bits : un melange 32/64 bits produit des
REM erreurs de DLL du type "ordinal introuvable" (cas de la v1.0.0).
python -c "import struct,sys; sys.exit(0 if struct.calcsize('P')*8==64 else 1)"
if errorlevel 1 (
  echo.
  echo ERREUR : ton Python est en 32 bits. Installe la version 64 bits
  echo de Python 3.11+ depuis python.org, puis relance ce script.
  pause
  exit /b 1
)

echo [2/5] Installation de PyInstaller 6 (version epinglee)...
python -m pip install --upgrade "pyinstaller>=6,<7"
if errorlevel 1 (
  echo ERREUR : installation de PyInstaller impossible. Verifie ta connexion.
  pause
  exit /b 1
)

echo [3/5] Nettoyage de l'ancien build (build\ et dist\ supprimes)...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [4/5] Compilation (mode dossier, sans UPX)...
python -m PyInstaller --clean --noconfirm ClipiaClean.spec
if errorlevel 1 (
  echo.
  echo ERREUR : la compilation a echoue. Lis les messages ci-dessus.
  pause
  exit /b 1
)

echo [5/5] Verification automatique du resultat...
if not exist "dist\ClipiaClean\ClipiaClean.exe" (
  echo ERREUR : dist\ClipiaClean\ClipiaClean.exe est introuvable.
  pause
  exit /b 1
)
REM La DLL Python doit etre a cote de l'exe : sinon Windows va chercher
REM une mauvaise DLL ailleurs et affiche "ordinal introuvable".
set DLL_OK=
for %%F in (dist\ClipiaClean\python3*.dll) do set DLL_OK=1
if not defined DLL_OK (
  echo ERREUR : aucune DLL python3*.dll a cote de l'executable.
  echo Le paquet est incomplet : compilation a refaire.
  pause
  exit /b 1
)
REM Taille totale du dossier : un vrai paquet Python + Tkinter fait
REM plusieurs Mo. La v1.0.0 cassee ne pesait que 300 Ko au total.
for /f %%S in ('powershell -NoProfile -Command "[math]::Round(((Get-ChildItem -Recurse 'dist\ClipiaClean' | Measure-Object Length -Sum).Sum/1MB),1)"') do set TAILLE=%%S
echo Taille du dossier dist\ClipiaClean : !TAILLE! Mo
powershell -NoProfile -Command "if (((Get-ChildItem -Recurse 'dist\ClipiaClean' | Measure-Object Length -Sum).Sum) -lt 2MB) { exit 1 } else { exit 0 }"
if errorlevel 1 (
  echo ERREUR : le dossier produit est trop petit (moins de 2 Mo).
  echo C'est le symptome de la v1.0.0 cassee : compilation incomplete.
  pause
  exit /b 1
)

echo.
echo ============================================================
echo  OK ! Clipia Clean est compile dans dist\ClipiaClean\
echo  Lance ClipiaClean.exe DANS ce dossier (garde les DLL a cote).
echo ============================================================
pause
