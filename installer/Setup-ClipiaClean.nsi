; ============================================================================
; Clipia Clean 1.2.0 - Installateur Windows (NSIS)
; Editeur : Clipia Studio
;
; Cet installateur empaquette l'APPLICATION COMPILEE (PyInstaller, dossier
; dist\ClipiaClean produit par la compilation) : un vrai ClipiaClean.exe
; autonome, avec ses DLL a cote. AUCUN Python a installer, AUCUN source .py
; installe, AUCUN raccourci vers pythonw : l'utilisateur final ne voit que
; Clipia Clean.
;
; Prerequis de compilation de l'installateur : le dossier dist\ClipiaClean
; doit exister (etape PyInstaller), sinon makensis echoue sur le File /r.
; Compilation : makensis Setup-ClipiaClean.nsi   (voir .github/workflows :
; sous GitHub Actions, tout est automatique sur une machine Windows propre.)
; ============================================================================

Unicode true
SetCompressor /SOLID lzma

!include "MUI2.nsh"
!include "LogicLib.nsh"

; --- Chemins (relatifs a ce script, dossier installer/) ----------------------
!define SRCROOT ".."
!define APPICON "${SRCROOT}\app\clipiaclean.ico"
!define BUILDDIR "${SRCROOT}\dist\ClipiaClean"
!define APPVERSION "1.2.0"

; --- Identite ----------------------------------------------------------------
Name "Clipia Clean"
OutFile "Setup-ClipiaClean.exe"
InstallDir "$LOCALAPPDATA\Programs\ClipiaClean"
RequestExecutionLevel user
BrandingText "Clipia Studio"

VIProductVersion "1.2.0.0"
VIAddVersionKey "ProductName" "Clipia Clean"
VIAddVersionKey "CompanyName" "Clipia Studio"
VIAddVersionKey "FileDescription" "Installateur de Clipia Clean (Clipia Studio)"
VIAddVersionKey "FileVersion" "${APPVERSION}"
VIAddVersionKey "ProductVersion" "${APPVERSION}"
VIAddVersionKey "LegalCopyright" "Clipia Studio"

; --- Interface (icone du fichier d'installation = logo Clipia Clean) ---------
!define MUI_ICON "${APPICON}"
!define MUI_UNICON "${APPICON}"
!define MUI_WELCOMEFINISHPAGE_BITMAP "${SRCROOT}\app\installateur-bienvenue.bmp"
!define MUI_UNWELCOMEFINISHPAGE_BITMAP "${SRCROOT}\app\installateur-bienvenue.bmp"
!define MUI_HEADERIMAGE
!define MUI_HEADERIMAGE_RIGHT
!define MUI_HEADERIMAGE_BITMAP "${SRCROOT}\app\installateur-bandeau.bmp"
!define MUI_HEADERIMAGE_UNBITMAP "${SRCROOT}\app\installateur-bandeau.bmp"
!define MUI_ABORTWARNING

!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_COMPONENTS
!insertmacro MUI_PAGE_DIRECTORY
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_TEXT "Lancer Clipia Clean"
!define MUI_FINISHPAGE_RUN_FUNCTION LaunchClipiaClean
!insertmacro MUI_PAGE_FINISH

!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES

!insertmacro MUI_LANGUAGE "French"

Function LaunchClipiaClean
  Exec '"$INSTDIR\ClipiaClean.exe"'
FunctionEnd

; ============================================================================
; Composants (page d'options a cocher)
; ============================================================================

Section "Clipia Clean (application compilee)" SEC_APP
  SectionIn RO

  ; Le programme compile complet : ClipiaClean.exe + dossier _internal (DLL).
  SetOutPath "$INSTDIR"
  File /r "${BUILDDIR}\*.*"

  ; Le mode d'emploi, a cote du programme.
  File "/oname=LISEZ-MOI.txt" "${SRCROOT}\LISEZ-MOI.txt"

  WriteUninstaller "$INSTDIR\Desinstaller-ClipiaClean.exe"

  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClipiaClean" "DisplayName" "Clipia Clean (Clipia Studio)"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClipiaClean" "DisplayVersion" "${APPVERSION}"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClipiaClean" "Publisher" "Clipia Studio"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClipiaClean" "DisplayIcon" "$INSTDIR\ClipiaClean.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClipiaClean" "UninstallString" "$INSTDIR\Desinstaller-ClipiaClean.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClipiaClean" "InstallLocation" "$INSTDIR"
SectionEnd

Section "Creer un raccourci sur le bureau" SEC_DESKTOP
  CreateShortcut "$DESKTOP\Clipia Clean.lnk" "$INSTDIR\ClipiaClean.exe" "" "$INSTDIR\ClipiaClean.exe" 0 SW_SHOWNORMAL "" "Clipia Clean (Clipia Studio)"
  SetOutPath "$INSTDIR"
SectionEnd

Section "Creer un raccourci dans le menu Demarrer" SEC_STARTMENU
  CreateDirectory "$SMPROGRAMS\Clipia Clean"
  CreateShortcut "$SMPROGRAMS\Clipia Clean\Clipia Clean.lnk" "$INSTDIR\ClipiaClean.exe" "" "$INSTDIR\ClipiaClean.exe" 0 SW_SHOWNORMAL "" "Clipia Clean (Clipia Studio)"
  CreateShortcut "$SMPROGRAMS\Clipia Clean\Desinstaller Clipia Clean.lnk" "$INSTDIR\Desinstaller-ClipiaClean.exe" "" "$INSTDIR\ClipiaClean.exe"
  SetOutPath "$INSTDIR"
SectionEnd

; --- Descriptions des composants ---------------------------------------------
LangString DESC_APP ${LANG_FRENCH} "L'application Clipia Clean compilee (obligatoire) : un vrai programme autonome, aucune installation de Python requise."
LangString DESC_DESKTOP ${LANG_FRENCH} "Ajoute un raccourci Clipia Clean sur le bureau, avec le logo Clipia Clean. Le raccourci lance directement ClipiaClean.exe."
LangString DESC_STARTMENU ${LANG_FRENCH} "Ajoute Clipia Clean (et son desinstalleur) dans le menu Demarrer."

!insertmacro MUI_FUNCTION_DESCRIPTION_BEGIN
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_APP} $(DESC_APP)
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_DESKTOP} $(DESC_DESKTOP)
  !insertmacro MUI_DESCRIPTION_TEXT ${SEC_STARTMENU} $(DESC_STARTMENU)
!insertmacro MUI_FUNCTION_DESCRIPTION_END

; ============================================================================
; Desinstallation
; ============================================================================
Section "Uninstall"
  Delete "$DESKTOP\Clipia Clean.lnk"
  Delete "$SMPROGRAMS\Clipia Clean\Clipia Clean.lnk"
  Delete "$SMPROGRAMS\Clipia Clean\Desinstaller Clipia Clean.lnk"
  RMDir "$SMPROGRAMS\Clipia Clean"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\ClipiaClean"
  RMDir /r "$INSTDIR"
SectionEnd
