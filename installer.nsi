Unicode true
!include MUI2.nsh
Name "Quirebolt"
OutFile "dist\Quirebolt-1.0.1-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Quirebolt"
RequestExecutionLevel user
SetCompressor /SOLID zlib
!define MUI_ICON "quirebolt.ico"
!define MUI_UNICON "quirebolt.ico"
!define UN "Software\Microsoft\Windows\CurrentVersion\Uninstall\Quirebolt"
!define CLS "Software\Classes"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN "$INSTDIR\Quirebolt.exe"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
Section "Quirebolt"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File /r "dist\Quirebolt\*.*"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Quirebolt.lnk" "$INSTDIR\Quirebolt.exe"
  CreateShortcut "$DESKTOP\Quirebolt.lnk" "$INSTDIR\Quirebolt.exe"
  WriteRegStr HKCU "${UN}" "DisplayName" "Quirebolt"
  WriteRegStr HKCU "${UN}" "DisplayVersion" "1.0.1"
  WriteRegStr HKCU "${UN}" "Publisher" "Quirebolt contributors"
  WriteRegStr HKCU "${UN}" "DisplayIcon" "$INSTDIR\Quirebolt.exe"
  WriteRegStr HKCU "${UN}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UN}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UN}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UN}" "NoModify" 1
  WriteRegDWORD HKCU "${UN}" "NoRepair" 1
  WriteRegStr HKCU "${CLS}\Quirebolt.PDF" "" "Quirebolt PDF"
  WriteRegStr HKCU "${CLS}\Quirebolt.PDF\DefaultIcon" "" "$INSTDIR\Quirebolt.exe,0"
  WriteRegStr HKCU "${CLS}\Quirebolt.PDF\shell\open\command" "" '"$INSTDIR\Quirebolt.exe" "%1"'
  WriteRegStr HKCU "${CLS}\Applications\Quirebolt.exe" "FriendlyAppName" "Quirebolt"
  WriteRegStr HKCU "${CLS}\Applications\Quirebolt.exe\SupportedTypes" ".pdf" ""
  WriteRegStr HKCU "${CLS}\Applications\Quirebolt.exe\shell\open\command" "" '"$INSTDIR\Quirebolt.exe" "%1"'
  WriteRegStr HKCU "${CLS}\.pdf\OpenWithProgids" "Quirebolt.PDF" ""
  WriteRegStr HKCU "Software\Quirebolt\Capabilities" "ApplicationName" "Quirebolt"
  WriteRegStr HKCU "Software\Quirebolt\Capabilities" "ApplicationDescription" "Read, edit and annotate PDFs offline"
  WriteRegStr HKCU "Software\Quirebolt\Capabilities\FileAssociations" ".pdf" "Quirebolt.PDF"
  WriteRegStr HKCU "Software\RegisteredApplications" "Quirebolt" "Software\Quirebolt\Capabilities"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
Section "Uninstall"
  SetShellVarContext current
  Delete "$SMPROGRAMS\Quirebolt.lnk"
  Delete "$DESKTOP\Quirebolt.lnk"
  DeleteRegKey HKCU "${UN}"
  DeleteRegKey HKCU "${CLS}\Quirebolt.PDF"
  DeleteRegKey HKCU "${CLS}\Applications\Quirebolt.exe"
  DeleteRegValue HKCU "${CLS}\.pdf\OpenWithProgids" "Quirebolt.PDF"
  DeleteRegValue HKCU "Software\RegisteredApplications" "Quirebolt"
  DeleteRegKey HKCU "Software\Quirebolt\Capabilities"
  DeleteRegKey /ifempty HKCU "Software\Quirebolt"
  !include "build\uninstall.nsh"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
