# -*- mode: python ; coding: utf-8 -*-
# Clipia Clean - specification PyInstaller 6 (compilation Windows).
# Build : pyinstaller ClipiaClean.spec   (ou build_windows.bat)
#
# v1.0.1 : mode ONEDIR (dossier dist\ClipiaClean\ avec l'exe et ses DLL
# cote a cote) et UPX desactive. Le mode onefile de la v1.0.0 a produit
# chez Fab un exe de 300 Ko (chargeur seul) qui refusait de demarrer
# ("ordinal 380 introuvable") : le dossier onedir est bien plus fiable
# contre ce type d'erreur de DLL.
# v1.2.0 : le nouveau logo central est embarque comme donnee de l'exe
# (logo-clipia-clean-ui.png a la racine des ressources PyInstaller).

a = Analysis(
    ['src/clipia_clean.py'],
    pathex=['src'],
    binaries=[],
    datas=[('app/logo-clipia-clean-ui.png', '.')],
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=['numpy', 'pandas', 'matplotlib', 'PIL', 'scipy'],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,      # onedir : les DLL restent a cote de l'exe
    name='ClipiaClean',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,                  # UPX desactivé : source classique d'exe corrompu
    console=False,              # application fenetree, pas de console
    icon='app/clipiaclean.ico',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name='ClipiaClean',
)
