@echo off
rem docs-send.bat - send every file of this folder (and its sub-folders) to Docs. Windows 10 and 11, only what
rem Windows brings: cmd and curl.exe (part of Windows since Windows 10 version 1803). No PowerShell.
rem
rem   docs-send [URL] [-t "tag1,tag2"] [--levels "list"] [--move] [--dry-run]
rem
rem Put it into the folder and double-click it, or call it in a command window inside the folder.
rem URL: your intake link (https://in.example.com/i/CODE; Docs - Settings - Sources) or the plain Docs address
rem (http://localhost:8080) when Docs runs without sign-in (DOCS_AUTH=none). Without URL: %DOCS_SEND_URL%, else
rem DOCS_URL below (the script downloaded in Docs has your link filled in there).
rem Lists in quotes: cmd splits arguments at commas, so write -t "Steuer,2026" and --levels "korrespondent,feld:Jahr".
rem
rem Sub-folders: by default every folder level becomes a tag of the files in it. --levels (or DOCS_LEVELS below, or
rem %DOCS_SEND_LEVELS%) says per level, from this folder down, what the folder name is: tag (schlagwort),
rem correspondent (korrespondent), type (dokumentart), field:Name (feld:Name, a custom field), skip (ignorieren).
rem Deeper levels are tags. Docs itself maps the levels (the same as for docs-send.sh): this script sends the file's
rem folder below the start folder and the list.
rem
rem One request per file. Taken files (accepted, already in Docs, or held for checking) stay; with --move they go to
rem the sub-folder "gesendet". Skipped: hidden files and folders, names starting with a dot, Thumbs.db, desktop.ini,
rem partial downloads (*.part, *.crdownload, *.tmp), the folder "gesendet" and this script.
rem Exit code: 0 all taken, 1 something failed (or the address, sign-in or certificate stopped the run), 2 wrong call.
rem Certificates are checked as usual; with Caddy's own certificate authority (a home-network name) import its root
rem certificate into the Windows certificate store first (Trusted Root Certification Authorities).
rem
rem How this script stays safe with any file name (self-review; it is tested on Linux only through docs-send.sh):
rem - Names are only ever expanded inside double quotes (Windows names cannot contain "), so & | < > ^ ( ) and ; ,
rem   in names are plain text, and never with CALL (which would expand % in a name a second time).
rem - Delayed expansion (!var!) is off while names are read and on only for single lines that use !var!: a name with
rem   ! is read with it off (it would lose its !), and a value expanded as !var! is not parsed again.
rem - Values leave a SETLOCAL block through a small temporary file (echo, then set /p), not through FOR /F, which
rem   would drop a name starting with ";".
rem - curl reads the file name from a config file (-K) in quotes, so ; and , in names are not taken as curl's own
rem   separators. Backslashes are doubled twice there: once for the config file, once for the quoted -F file name.
rem   The name Docs gets is given as filename="..." (a Windows name has no backslash and no quote to escape).
rem - The texts of this script are ASCII on purpose (German without umlauts): cmd reads the script in the console's
rem   code page, older Windows 10 builds misread UTF-8 lines of a batch file. File names themselves are UTF-8: the
rem   script switches the console to code page 65001 and back at the end.
rem - Known limits: a curl.exe of Windows older than 2021 may not open file names beyond ASCII (it then reports
rem   "Failed to open/read local data" for that file); paths longer than about 1000 characters are not sent.

setlocal EnableExtensions DisableDelayedExpansion
set "DS_OLDCP="
for /f "tokens=2 delims=:" %%c in ('chcp') do set "DS_OLDCP=%%c"
if defined DS_OLDCP set "DS_OLDCP=%DS_OLDCP: =%"
if defined DS_OLDCP set "DS_OLDCP=%DS_OLDCP:.=%"
chcp 65001 >nul

set "DOCS_URL="
set "DOCS_LEVELS="

set "DS_SELF=%~f0"
set "DS_DE="
set "DS_LOC="
for /f "tokens=3" %%l in ('reg query "HKCU\Control Panel\International" /v LocaleName 2^>nul ^| find /i "LocaleName"') do set "DS_LOC=%%l"
if defined DS_LOC if /i "%DS_LOC:~0,2%"=="de" set "DS_DE=1"
set "DS_ACCEPT=en"
if defined DS_DE set "DS_ACCEPT=de"
call :texts

set "DS_URL="
set "DS_TAGS="
set "DS_LEVELS="
set "DS_LSET="
set "DS_MOVE="
set "DS_DRY="
:args
if "%~1"=="" goto args_done
if /i "%~1"=="-h" goto help
if /i "%~1"=="--help" goto help
if /i "%~1"=="/?" goto help
if /i "%~1"=="--move" (set "DS_MOVE=1" & shift & goto args)
if /i "%~1"=="--dry-run" (set "DS_DRY=1" & shift & goto args)
if /i "%~1"=="-n" (set "DS_DRY=1" & shift & goto args)
if /i "%~1"=="-t" (set "DS_TAGS=%~2" & shift & shift & goto args)
if /i "%~1"=="--tags" (set "DS_TAGS=%~2" & shift & shift & goto args)
if /i "%~1"=="-l" (set "DS_LEVELS=%~2" & set "DS_LSET=1" & shift & shift & goto args)
if /i "%~1"=="--levels" (set "DS_LEVELS=%~2" & set "DS_LSET=1" & shift & shift & goto args)
set "DS_ARG=%~1"
if "%DS_ARG:~0,1%"=="-" (call :sayv DS_T_OPTION DS_ARG & goto usage_error)
if defined DS_URL (call :sayv DS_T_ONEURL DS_ARG & goto usage_error)
set "DS_URL=%~1"
shift
goto args
:args_done

if not defined DS_URL set "DS_URL=%DOCS_SEND_URL%"
if not defined DS_URL set "DS_URL=%DOCS_URL%"
if not defined DS_LSET set "DS_LEVELS=%DOCS_SEND_LEVELS%"
if not defined DS_LSET if not defined DS_LEVELS set "DS_LEVELS=%DOCS_LEVELS%"
if not defined DS_URL goto help_error
if "%DS_URL:~-1%"=="/" set "DS_URL=%DS_URL:~0,-1%"
if /i "%DS_URL:~0,7%"=="http://" goto url_ok
if /i "%DS_URL:~0,8%"=="https://" goto url_ok
call :sayv DS_T_SCHEME DS_URL
goto usage_error
:url_ok
set "DS_KIND=intake"
set "DS_TARGET=%DS_URL%"
if "%DS_URL:/i/=%"=="%DS_URL%" set "DS_KIND=docs"
if "%DS_KIND%"=="docs" set "DS_TARGET=%DS_URL%/api/v1/device/upload"

rem the list of levels: every entry known (Docs checks it again)
set "DS_BAD="
if defined DS_LEVELS for %%L in ("%DS_LEVELS:,=" "%") do call :check_level "%%~L"
if defined DS_BAD (call :sayv DS_T_LEVEL DS_BAD & goto usage_error)

where curl.exe >nul 2>nul || (call :say DS_T_NOCURL & goto usage_error)

rem the start folder, with a backslash at the end, and its length (the relative path of a file starts after it)
set "DS_START=%CD%"
set "DS_PREFIX=%CD%"
if not "%DS_PREFIX:~-1%"=="\" set "DS_PREFIX=%DS_PREFIX%\"
call :strlen
set "DS_WORK=%TEMP%\docs-send-%RANDOM%%RANDOM%"
mkdir "%DS_WORK%" 2>nul || (call :say DS_T_NOTEMP & goto usage_error)
rem its short (8.3) name: plain ASCII also under a user name with umlauts, for an older curl.exe
for %%W in ("%DS_WORK%") do set "DS_WORK=%%~sW"

rem what every request carries: the address, where the answer goes, the -t tags and the levels
set "DS_OUTQ=%DS_WORK:\=\\%\\out.json"
> "%DS_WORK%\base.cfg" echo(url = "%DS_TARGET%"
>>"%DS_WORK%\base.cfg" echo(output = "%DS_OUTQ%"
>>"%DS_WORK%\base.cfg" echo(write-out = "%%{http_code}"
>>"%DS_WORK%\base.cfg" echo(header = "Accept-Language: %DS_ACCEPT%"
>>"%DS_WORK%\base.cfg" echo(silent
>>"%DS_WORK%\base.cfg" echo(show-error
>>"%DS_WORK%\base.cfg" echo(connect-timeout = 30
if defined DS_TAGS set "DS_TAGS=%DS_TAGS:"=%"
if defined DS_TAGS set "DS_TAGS=%DS_TAGS:\=\\%"
if defined DS_TAGS for %%T in ("%DS_TAGS:,=" "%") do if not "%%~T"=="" >>"%DS_WORK%\base.cfg" echo(form-string = "tags=%%~T"
if defined DS_LEVELS set "DS_LEVELS=%DS_LEVELS:"=%"
if defined DS_LEVELS >>"%DS_WORK%\base.cfg" echo(form-string = "levels=%DS_LEVELS%"

set /a DS_N=0, DS_TOTAL=0, DS_OK=0, DS_TAKEN=0, DS_FAILED=0, DS_SKIPPED=0, DS_STOP=0
for /f %%c in ('dir /b /s /a:-d-h-s "%DS_START%" 2^>nul ^| find /c /v ""') do set "DS_TOTAL=%%c"
if defined DS_DRY (call :sayv DS_T_DRY DS_TARGET)
for /f "delims=" %%F in ('dir /b /s /o:n /a:-d-h-s "%DS_START%" 2^>nul') do (
  set "DS_FULL=%%F"
  set "DS_NAME=%%~nxF"
  set "DS_STEM=%%~nF"
  set "DS_EXT=%%~xF"
  set "DS_DIRP=%%~dpF"
  call :one
  if errorlevel 3 goto stop
)
goto summary

:stop
set "DS_STOP=1"
:summary
if not defined DS_DRY call :summary_line
rd /s /q "%DS_WORK%" 2>nul
set "DS_EXIT=0"
if %DS_FAILED% gtr 0 set "DS_EXIT=1"
if "%DS_STOP%"=="1" set "DS_EXIT=1"
goto end

rem ---------------------------------------------------------------------------------------------------------------
rem One file (delayed expansion off; the main loop set DS_FULL, DS_NAME, DS_STEM, DS_EXT, DS_DIRP).
rem exit /b 3: stop the whole run.
:one
set /a DS_N+=1
setlocal EnableDelayedExpansion
>"!DS_WORK!\v1.txt" echo(!DS_FULL:~%DS_LEN%!
>"!DS_WORK!\v2.txt" echo(!DS_DIRP:~%DS_LEN%!
endlocal
set "DS_REL="
set "DS_RDIR="
<"%DS_WORK%\v1.txt" set /p "DS_REL="
<"%DS_WORK%\v2.txt" set /p "DS_RDIR="
if defined DS_RDIR set "DS_RDIR=%DS_RDIR:~0,-1%"
if not defined DS_REL goto one_skip
if /i "%DS_FULL%"=="%DS_SELF%" exit /b 0
if /i "%DS_NAME%"=="Thumbs.db" goto one_skip
if /i "%DS_NAME%"=="desktop.ini" goto one_skip
if /i "%DS_NAME%"=="docs-send.bat" goto one_skip
if /i "%DS_NAME%"=="docs-send.sh" goto one_skip
if /i "%DS_EXT%"==".part" goto one_skip
if /i "%DS_EXT%"==".crdownload" goto one_skip
if /i "%DS_EXT%"==".tmp" goto one_skip
if "%DS_NAME:~0,1%"=="." goto one_skip
if not defined DS_RDIR goto one_checked
set "DS_T=\%DS_RDIR%"
if not "%DS_T:\.=%"=="%DS_T%" goto one_skip
if /i "%DS_RDIR%"=="gesendet" goto one_skip
if /i "%DS_RDIR:~0,9%"=="gesendet\" goto one_skip
call :hidden
if defined DS_HID goto one_skip
:one_checked
if not defined DS_DRY goto one_send
setlocal EnableDelayedExpansion
if defined DS_RDIR (echo([!DS_N!/!DS_TOTAL!] !DS_REL!   !DS_T_FOLDER! !DS_RDIR!) else (echo([!DS_N!/!DS_TOTAL!] !DS_REL!)
endlocal
exit /b 0

:one_send
copy /y "%DS_WORK%\base.cfg" "%DS_WORK%\req.cfg" >nul
set "DS_P=%DS_REL:\=\\\\%"
set "DS_Q="
if defined DS_RDIR set "DS_Q=%DS_RDIR:\=\\%"
setlocal EnableDelayedExpansion
>>"!DS_WORK!\req.cfg" echo(form = "files=@\"!DS_P!\";filename=\"!DS_NAME!\""
if defined DS_Q >>"!DS_WORK!\req.cfg" echo(form-string = "folder=!DS_Q!"
<nul set /p "=[!DS_N!/!DS_TOTAL!] !DS_REL! ... "
endlocal
set /a DS_TRY=0
:one_again
del "%DS_WORK%\out.json" 2>nul
set "DS_CODE="
set "DS_J="
curl.exe -K "%DS_WORK%\req.cfg" >"%DS_WORK%\code.txt" 2>"%DS_WORK%\err.txt"
set "DS_RC=%errorlevel%"
<"%DS_WORK%\code.txt" set /p "DS_CODE="
if exist "%DS_WORK%\out.json" <"%DS_WORK%\out.json" set /p "DS_J="
if not "%DS_RC%"=="0" goto one_curl_failed
if not "%DS_CODE%"=="429" goto one_answer
if %DS_TRY% geq 3 goto one_answer
set /a DS_TRY+=1
call :say_on DS_T_WAIT
ping -n 62 127.0.0.1 >nul
goto one_again

:one_curl_failed
call :say DS_T_FAILED
type "%DS_WORK%\err.txt"
set /a DS_FAILED+=1
if "%DS_RC%"=="6" (call :sayv DS_T_UNREACHABLE DS_TARGET & exit /b 3)
if "%DS_RC%"=="7" (call :sayv DS_T_UNREACHABLE DS_TARGET & exit /b 3)
if "%DS_RC%"=="28" (call :sayv DS_T_UNREACHABLE DS_TARGET & exit /b 3)
if "%DS_RC%"=="35" (call :sayv DS_T_TLS DS_TARGET & exit /b 3)
for %%r in (51 58 59 60 77 83 90 91) do if "%DS_RC%"=="%%r" (call :say DS_T_CERT & exit /b 3)
exit /b 0

:one_answer
if "%DS_CODE%"=="401" goto one_signin
if "%DS_CODE%"=="403" goto one_signin
if "%DS_CODE%"=="404" (call :say DS_T_FAILED & call :sayv DS_T_LINK DS_TARGET & set /a DS_FAILED+=1 & exit /b 3)
set "DS_R=failed"
setlocal EnableDelayedExpansion
set "R=failed"
set "J=!DS_J!"
if "!DS_CODE:~0,1!"=="2" (
  if not "!J:"status":202=!"=="!J!" set "R=held"
  if not "!J:"status":409=!"=="!J!" set "R=there"
  if not "!J:"errors":[]=!"=="!J!" set "R=ok"
  if not "!J:"accepted":1=!"=="!J!" set "R=ok"
)
endlocal & set "DS_R=%R%"
if "%DS_R%"=="ok" (call :say DS_T_OK & set /a DS_OK+=1 & goto one_taken)
if "%DS_R%"=="there" (call :say DS_T_THERE & set /a DS_TAKEN+=1 & goto one_taken)
if "%DS_R%"=="held" (call :say DS_T_HELD & set /a DS_TAKEN+=1 & goto one_taken)
call :say_code DS_T_FAILED
call :messages errors
set /a DS_FAILED+=1
if "%DS_CODE%"=="400" (call :say DS_T_REFUSED & exit /b 3)
exit /b 0

:one_signin
call :say DS_T_FAILED
set /a DS_FAILED+=1
if "%DS_KIND%"=="docs" (call :say DS_T_SIGNIN) else (call :say DS_T_NOTALLOWED)
exit /b 3

:one_taken
call :messages warnings
if defined DS_MOVE call :move
exit /b 0

:one_skip
set /a DS_SKIPPED+=1
exit /b 0

rem ---------------------------------------------------------------------------------------------------------------
rem A folder between the start folder and the file with the attribute "hidden": DS_HID=1 (dir /a:-h only leaves
rem out hidden files, not the files in hidden folders).
:hidden
set "DS_HID="
set "DS_D=%DS_DIRP%"
set /a DS_GUARD=0
:hidden_next
if /i "%DS_D%"=="%DS_PREFIX%" exit /b 0
if "%DS_D:~-2%"==":\" exit /b 0
set /a DS_GUARD+=1
if %DS_GUARD% gtr 100 exit /b 0
set "DS_AT="
for %%A in ("%DS_D:~0,-1%") do (
  set "DS_AT=%%~aA"
  set "DS_D=%%~dpA"
)
if not defined DS_AT exit /b 0
if /i "%DS_AT:~3,1%"=="h" (set "DS_HID=1" & exit /b 0)
goto hidden_next

rem Move the file to gesendet\<its folder>\, with " (2)" before the extension when the name is taken there.
:move
set "DS_TO=%DS_PREFIX%gesendet"
if defined DS_RDIR set "DS_TO=%DS_TO%\%DS_RDIR%"
if not exist "%DS_TO%\" mkdir "%DS_TO%" 2>nul
set "DS_DEST=%DS_TO%\%DS_NAME%"
if not exist "%DS_DEST%" goto move_now
set /a DS_I=2
:move_next
set "DS_DEST=%DS_TO%\%DS_STEM% (%DS_I%)%DS_EXT%"
if not exist "%DS_DEST%" goto move_now
set /a DS_I+=1
goto move_next
:move_now
move /y "%DS_FULL%" "%DS_DEST%" >nul 2>nul && exit /b 0
call :say DS_T_NOTMOVED
set /a DS_FAILED+=1
exit /b 0

rem The "message" texts of one array of the answer (errors or warnings), one per line. The answer starts
rem {"accepted":N,"warnings":[...],"errors":[...]} (intake link) or {"warnings":[...],"errors":[...],"added":...}
rem (Docs); DS_J holds its first 1021 characters. A ! in a message is lost here (only in what is shown).
:messages
setlocal EnableDelayedExpansion
set "W=!DS_J!"
set "W=!W:*"%~1":[=!"
if "!W!"=="!DS_J!" goto messages_end
if "!W:~0,1!"=="]" goto messages_end
set "W=!W:],"errors":=|!"
set "W=!W:],"added":=|!"
for /f "tokens=1 delims=|" %%a in ("!W!") do set "W=%%a"
:messages_next
set "V=!W:*"message":"=!"
if "!V!"=="!W!" goto messages_end
set "W=!V!"
for /f tokens^=1^ delims^=^" %%a in ("!W!") do echo(    !DS_T_NOTE! %%a
goto messages_next
:messages_end
endlocal
exit /b 0

rem Level entry %1: known key, or DS_BAD.
:check_level
set "DS_L=%~1"
for /f "tokens=*" %%x in ("%DS_L%") do set "DS_L=%%x"
:check_level_trim
if not defined DS_L exit /b 0
if "%DS_L:~-1%"==" " (set "DS_L=%DS_L:~0,-1%" & goto check_level_trim)
for %%k in (tag tags schlagwort correspondent korrespondent type doctype dokumentart skip ignorieren) do if /i "%DS_L%"=="%%k" exit /b 0
if /i "%DS_L:~0,6%"=="field:" if not "%DS_L:~6%"=="" exit /b 0
if /i "%DS_L:~0,5%"=="feld:" if not "%DS_L:~5%"=="" exit /b 0
set "DS_BAD=%DS_L%"
exit /b 0

rem Length of DS_PREFIX in DS_LEN.
:strlen
setlocal EnableDelayedExpansion
set "s=!DS_PREFIX!#"
set "len=0"
for %%P in (4096 2048 1024 512 256 128 64 32 16 8 4 2 1) do if not "!s:~%%P,1!"=="" (
  set /a "len+=%%P"
  set "s=!s:~%%P!"
)
endlocal & set "DS_LEN=%len%"
exit /b 0

rem Texts: say VAR prints the text in VAR; sayv VAR VALUE prints "text: value"; say_on prints without a line end;
rem say_code adds the HTTP status. Always through !var!, so no character of a value is read as a command.
:say
setlocal EnableDelayedExpansion
echo(!%~1!
endlocal
exit /b 0
:sayv
setlocal EnableDelayedExpansion
echo(!%~1!: !%~2!
endlocal
exit /b 0
:say_on
setlocal EnableDelayedExpansion
<nul set /p "=!%~1! "
endlocal
exit /b 0
:say_code
setlocal EnableDelayedExpansion
echo(!%~1! (HTTP !DS_CODE!)
endlocal
exit /b 0

:summary_line
setlocal EnableDelayedExpansion
echo(!DS_T_SENT! !DS_OK!, !DS_T_SUMTAKEN! !DS_TAKEN!, !DS_T_SUMFAILED! !DS_FAILED!, !DS_T_SUMSKIPPED! !DS_SKIPPED!
endlocal
exit /b 0

:texts
if defined DS_DE goto texts_de
set "DS_T_OK=ok"
set "DS_T_THERE=already in Docs"
set "DS_T_HELD=taken, held for checking"
set "DS_T_FAILED=failed"
set "DS_T_NOTE=note:"
set "DS_T_FOLDER=folder:"
set "DS_T_WAIT=(limit of the intake link: waiting a minute)"
set "DS_T_DRY=Dry run, nothing is sent. Target"
set "DS_T_SENT=Sent:"
set "DS_T_SUMTAKEN=already there or held:"
set "DS_T_SUMFAILED=failed:"
set "DS_T_SUMSKIPPED=skipped:"
set "DS_T_OPTION=Unknown option (see --help)"
set "DS_T_ONEURL=Only one address (lists in quotes: -t "a,b")"
set "DS_T_SCHEME=The address starts with https:// or http://"
set "DS_T_LEVEL=Unknown entry in --levels (tag, correspondent, type, field:Name, skip)"
set "DS_T_NOCURL=curl.exe is missing (it comes with Windows 10 from version 1803 on)"
set "DS_T_NOTEMP=No temporary folder could be made"
set "DS_T_UNREACHABLE=Docs cannot be reached"
set "DS_T_TLS=The secure connection failed (right address and port? https:// or http://?)"
set "DS_T_CERT=The server's certificate is not trusted (with an own certificate authority, import its root certificate into the Windows certificate store)"
set "DS_T_LINK=This intake link is not valid (any more); the current one is in Docs under Settings - Sources"
set "DS_T_SIGNIN=Docs asks for sign-in: its plain address works only without sign-in (DOCS_AUTH=none). Use your intake link (Settings - Sources)"
set "DS_T_NOTALLOWED=Not allowed"
set "DS_T_REFUSED=Docs refused the request"
set "DS_T_NOTMOVED=    could not be moved"
exit /b 0
:texts_de
set "DS_T_OK=ok"
set "DS_T_THERE=schon in Docs"
set "DS_T_HELD=angenommen, zur Pruefung zurueckgehalten"
set "DS_T_FAILED=fehlgeschlagen"
set "DS_T_NOTE=Hinweis:"
set "DS_T_FOLDER=Ordner:"
set "DS_T_WAIT=(Grenze des Einwurf-Links: eine Minute warten)"
set "DS_T_DRY=Probelauf, nichts wird gesendet. Ziel"
set "DS_T_SENT=Gesendet:"
set "DS_T_SUMTAKEN=schon da oder zurueckgehalten:"
set "DS_T_SUMFAILED=fehlgeschlagen:"
set "DS_T_SUMSKIPPED=uebersprungen:"
set "DS_T_OPTION=Unbekannte Option (siehe --help)"
set "DS_T_ONEURL=Nur eine Adresse (Listen in Anfuehrungszeichen: -t "a,b")"
set "DS_T_SCHEME=Die Adresse beginnt mit https:// oder http://"
set "DS_T_LEVEL=Unbekannter Eintrag in --levels (schlagwort, korrespondent, dokumentart, feld:Name, ignorieren)"
set "DS_T_NOCURL=curl.exe fehlt (es ist ab Windows 10 Version 1803 dabei)"
set "DS_T_NOTEMP=Es liess sich kein temporaerer Ordner anlegen"
set "DS_T_UNREACHABLE=Docs ist nicht erreichbar"
set "DS_T_TLS=Die sichere Verbindung kam nicht zustande (Adresse und Port richtig? https:// oder http://?)"
set "DS_T_CERT=Dem Zertifikat des Servers wird nicht vertraut (bei eigener Zertifizierungsstelle deren Stammzertifikat in den Windows-Zertifikatspeicher importieren)"
set "DS_T_LINK=Dieser Einwurf-Link gilt nicht (mehr); den aktuellen gibt es in Docs unter Einstellungen - Quellen"
set "DS_T_SIGNIN=Docs verlangt eine Anmeldung: die Adresse von Docs selbst geht nur ohne Anmeldung (DOCS_AUTH=none). Bitte den Einwurf-Link nehmen (Einstellungen - Quellen)"
set "DS_T_NOTALLOWED=Nicht erlaubt"
set "DS_T_REFUSED=Docs hat die Anfrage abgelehnt"
set "DS_T_NOTMOVED=    konnte nicht verschoben werden"
exit /b 0

:help
call :help_text
set "DS_EXIT=0"
goto end
:help_error
call :help_text
:usage_error
set "DS_EXIT=2"
if defined DS_WORK rd /s /q "%DS_WORK%" 2>nul
goto end

:help_text
if defined DS_DE goto help_de
echo docs-send.bat - sends every file of this folder (with its sub-folders) to Docs.
echo.
echo   docs-send [URL] [-t "tag1,tag2"] [--levels "list"] [--move] [--dry-run]
echo.
echo URL        Your intake link (https://in.example.com/i/CODE; Docs - Settings - Sources) or the address of
echo            Docs itself (http://localhost:8080) when Docs runs without sign-in. Without it: DOCS_SEND_URL,
echo            else DOCS_URL at the top of this script.
echo -t         Tags for all files, separated by commas, in quotes.
echo --levels   What each folder level is, in quotes, from here down: tag, correspondent, type, field:Name,
echo            skip (or schlagwort, korrespondent, dokumentart, feld:Name, ignorieren). Deeper levels become
echo            tags. Without it every level is a tag. Example:
echo              --levels "correspondent,field:Year"   Utility\2026\bill.pdf: correspondent Utility, Year 2026
echo --move     Move sent files into the sub-folder "gesendet" (else they stay; Docs recognises files sent twice).
echo --dry-run  Only show what would be sent.
echo.
echo Skipped: hidden files and folders, Thumbs.db, desktop.ini, partial downloads (*.part, *.crdownload, *.tmp),
echo the folder "gesendet" and this script. Certificates are checked; with an own certificate authority (Caddy in
echo the home network) import its root certificate into the Windows certificate store first.
exit /b 0
:help_de
echo docs-send.bat - schickt alle Dateien dieses Ordners (mit Unterordnern) an Docs.
echo.
echo   docs-send [ADRESSE] [-t "schlagwort1,schlagwort2"] [--levels "liste"] [--move] [--dry-run]
echo.
echo ADRESSE    Dein Einwurf-Link (https://in.example.com/i/CODE; Docs - Einstellungen - Quellen) oder die Adresse
echo            von Docs selbst (http://localhost:8080), wenn Docs ohne Anmeldung laeuft. Ohne Angabe:
echo            DOCS_SEND_URL, sonst DOCS_URL oben im Skript.
echo -t         Schlagworte fuer alle Dateien, mit Komma getrennt, in Anfuehrungszeichen.
echo --levels   Was jede Ordnerebene ist, in Anfuehrungszeichen, von hier abwaerts: schlagwort, korrespondent,
echo            dokumentart, feld:Name, ignorieren (oder tag, correspondent, type, field:Name, skip). Tiefere
echo            Ebenen werden Schlagworte. Ohne Angabe ist jede Ebene ein Schlagwort. Beispiel:
echo              --levels "korrespondent,feld:Jahr"   Stadtwerke\2026\rechnung.pdf: Korrespondent Stadtwerke, Jahr 2026
echo --move     Gesendete Dateien in den Unterordner "gesendet" verschieben (sonst bleiben sie liegen; Docs
echo            erkennt doppelt Geschicktes).
echo --dry-run  Nur anzeigen, was gesendet wuerde.
echo.
echo Uebersprungen werden versteckte Dateien und Ordner, Thumbs.db, desktop.ini, halbe Downloads (*.part,
echo *.crdownload, *.tmp), der Ordner "gesendet" und das Skript selbst. Zertifikate werden geprueft; bei eigener
echo Zertifizierungsstelle (Caddy im Heimnetz) deren Stammzertifikat vorher in Windows importieren.
exit /b 0

:end
rem Double-clicked (cmd /c with this script): keep the window open to read the result.
setlocal EnableDelayedExpansion
set "DS_PAUSE="
if not "!cmdcmdline:%~nx0=!"=="!cmdcmdline!" set "DS_PAUSE=1"
endlocal & set "DS_PAUSE=%DS_PAUSE%"
if defined DS_PAUSE pause
if defined DS_OLDCP chcp %DS_OLDCP% >nul
endlocal & exit /b %DS_EXIT%
