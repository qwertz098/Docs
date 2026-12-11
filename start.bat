@echo off
rem Docs on Windows without Docker: fetch the newest version, set up Python, build the web app, start.
rem Needs: Python 3.12+ (python.org, "py" launcher). Optional: Git (updates), Node.js 22+ (web app), Tesseract (OCR).
rem Settings: optional file start.env next to this file, lines KEY=VALUE (e.g. DOCS_PORT=8090, DOCS_AUTH=local).
setlocal EnableExtensions
cd /d "%~dp0"
title Docs

rem --- 1. newest version --------------------------------------------------------------------------------------
where git >nul 2>&1
if errorlevel 1 (
  echo [Docs] Git not found: no update, starting the version in this folder.
) else if exist ".git" (
  echo [Docs] Fetching the newest version ...
  git pull --ff-only
  if errorlevel 1 echo [Docs] Update not possible ^(local changes or no connection^). Starting the version in this folder.
)

rem --- 2. Python and virtual environment ----------------------------------------------------------------------
set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY (
  where python >nul 2>&1 && set "PY=python"
)
if not defined PY (
  echo [Docs] Python not found. Install Python 3.12 or newer from python.org ^(tick "Add to PATH"^).
  goto :fail
)
if not exist "backend\.venv\Scripts\python.exe" (
  echo [Docs] Creating the Python environment ...
  %PY% -m venv backend\.venv
  if errorlevel 1 goto :fail
)
set "VPY=%~dp0backend\.venv\Scripts\python.exe"
echo [Docs] Installing requirements ...
"%VPY%" -m pip install --disable-pip-version-check -q --upgrade pip
"%VPY%" -m pip install --disable-pip-version-check -q -r backend\requirements.txt
if errorlevel 1 goto :fail

rem --- 3. web app (only with Node.js; without it the API and Swagger still run) -----------------------------
where npm >nul 2>&1
if errorlevel 1 (
  if not exist "frontend\dist\index.html" echo [Docs] Node.js not found: no web app, only the API at /docs.
) else (
  echo [Docs] Building the web app ...
  pushd frontend
  call npm ci --no-audit --no-fund --loglevel=error
  if not errorlevel 1 call npm run build --silent
  if errorlevel 1 echo [Docs] Web app build failed, using the previous build if there is one.
  popd
)

rem --- 4. settings and start ----------------------------------------------------------------------------------
if not defined DOCS_DATA_DIR set "DOCS_DATA_DIR=%~dp0data"
if not defined DOCS_CONSUME_DIR set "DOCS_CONSUME_DIR=%~dp0consume"
if exist "frontend\dist\index.html" set "DOCS_WEB_DIR=%~dp0frontend\dist"
set "DOCS_PORT=8090"
set "DOCS_BIND=127.0.0.1"
if exist "start.env" (
  for /f "usebackq eol=# tokens=1* delims==" %%A in ("start.env") do set "%%A=%%B"
)
if not defined DOCS_INTERNAL_URL set "DOCS_INTERNAL_URL=http://127.0.0.1:%DOCS_PORT%"
if not exist "%DOCS_DATA_DIR%" mkdir "%DOCS_DATA_DIR%"
where tesseract >nul 2>&1
if errorlevel 1 if not defined DOCS_OCR_URL echo [Docs] Tesseract not found: scans without a text layer stay without text for now.

echo.
echo [Docs] Running at http://%DOCS_BIND%:%DOCS_PORT%/   ^(API: /docs, MCP: /mcp^)   Stop: Ctrl+C
echo [Docs] Data: %DOCS_DATA_DIR%
rem open the browser once the server had a few seconds to start
start "" /b cmd /c "timeout /t 5 /nobreak >nul & start "" http://127.0.0.1:%DOCS_PORT%/"
cd backend
"%VPY%" -m uvicorn app.main:create_app --factory --host %DOCS_BIND% --port %DOCS_PORT%
goto :eof

:fail
echo.
echo [Docs] Start failed, see the messages above.
pause
exit /b 1
