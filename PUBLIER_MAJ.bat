@echo off
rem ============================================================
rem  Publie une MISE A JOUR de Montage Studio (quelques Mo) sur GitHub.
rem  Toutes les apps installees (toi + tes clients) la recoivent a leur prochain lancement.
rem ============================================================
chcp 65001 >nul
setlocal EnableDelayedExpansion
pushd "%~dp0"
set PYTHONUTF8=1
set "VPY=.venv\Scripts\python.exe"
if not exist "%VPY%" ( echo Lance d'abord STUDIO.bat (il installe Python) & pause & exit /b )
if not exist "update_repo.txt" ( echo update_repo.txt manquant : fais Pull origin dans GitHub Desktop & pause & exit /b )

rem ---- outil GitHub (gh)
set "PATH=%ProgramFiles%\GitHub CLI;%LOCALAPPDATA%\Microsoft\WinGet\Links;%PATH%"
where gh >nul 2>nul
if errorlevel 1 (
  echo [INSTALL] Outil GitHub ^(gh^)...
  winget install -e --id GitHub.cli --accept-package-agreements --accept-source-agreements
  set "PATH=%ProgramFiles%\GitHub CLI;!PATH!"
)
gh auth status >nul 2>nul
if errorlevel 1 (
  echo.
  echo Connexion a ton compte GitHub ^(une seule fois, ca ouvre le navigateur^) :
  gh auth login --web --git-protocol https
)

rem version suivante automatique, notes = dernier changement recupere avec Pull origin
"%VPY%" publish.py %*
if errorlevel 1 ( echo [ERREUR] publication & pause & exit /b )
echo.
echo Ton app installee et celles de tes clients la proposent au prochain lancement ^(bouton Redemarrer^).
pause
