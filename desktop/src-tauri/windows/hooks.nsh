; Installer hooks (Tauri NSIS, per-user install): "Send to › Docs" and "Open with › Docs" for common document types.
; Nothing becomes the default program of a file type; uninstalling removes all of it again.
; Rollouts (preset.rs): a docs-desktop.json next to the setup .exe is copied into the install folder, where the app
; reads it at its first start without profiles (the preset Docs server). An update runs the setup from a temporary
; folder and finds none there; the preset matters only for the first start anyway.

!macro NSIS_HOOK_POSTINSTALL
  IfFileExists "$EXEDIR\docs-desktop.json" 0 +2
    CopyFiles /SILENT "$EXEDIR\docs-desktop.json" "$INSTDIR\docs-desktop.json"
  CreateShortCut "$APPDATA\Microsoft\Windows\SendTo\Docs.lnk" "$INSTDIR\docs-desktop.exe" "--send" "$INSTDIR\docs-desktop.exe" 0
  WriteRegStr HKCU "Software\Classes\Applications\docs-desktop.exe\shell\open\command" "" '"$INSTDIR\docs-desktop.exe" --send "%1"'
  WriteRegStr HKCU "Software\Classes\Applications\docs-desktop.exe" "FriendlyAppName" "Docs"
  !insertmacro DOCS_OPEN_WITH ".pdf"
  !insertmacro DOCS_OPEN_WITH ".jpg"
  !insertmacro DOCS_OPEN_WITH ".jpeg"
  !insertmacro DOCS_OPEN_WITH ".png"
  !insertmacro DOCS_OPEN_WITH ".tif"
  !insertmacro DOCS_OPEN_WITH ".tiff"
  !insertmacro DOCS_OPEN_WITH ".eml"
  !insertmacro DOCS_OPEN_WITH ".docx"
  !insertmacro DOCS_OPEN_WITH ".xlsx"
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  Delete "$INSTDIR\docs-desktop.json"
  Delete "$APPDATA\Microsoft\Windows\SendTo\Docs.lnk"
  DeleteRegKey HKCU "Software\Classes\Applications\docs-desktop.exe"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".pdf"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".jpg"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".jpeg"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".png"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".tif"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".tiff"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".eml"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".docx"
  !insertmacro DOCS_OPEN_WITH_REMOVE ".xlsx"
!macroend

!macro DOCS_OPEN_WITH EXT
  WriteRegStr HKCU "Software\Classes\${EXT}\OpenWithList\docs-desktop.exe" "" ""
  WriteRegStr HKCU "Software\Classes\Applications\docs-desktop.exe\SupportedTypes" "${EXT}" ""
!macroend

!macro DOCS_OPEN_WITH_REMOVE EXT
  DeleteRegKey HKCU "Software\Classes\${EXT}\OpenWithList\docs-desktop.exe"
!macroend

!macro NSIS_HOOK_PREINSTALL
!macroend

!macro NSIS_HOOK_POSTUNINSTALL
!macroend
