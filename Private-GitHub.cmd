@echo off
cd /d "%~dp0"
where gh >nul 2>nul || (echo Install GitHub CLI and Git first. & pause & exit /b 1)
gh auth status >nul 2>nul || gh auth login --hostname github.com --web --git-protocol https
for /f "delims=" %%A in ('gh api user --jq .login') do set "LOGIN=%%A"
if /I not "%LOGIN%"=="Kr1sh69" (echo Switch to Kr1sh69 before publishing. & pause & exit /b 1)
git rev-parse --show-toplevel || (echo Extract the complete archive including .git first. & pause & exit /b 1)
gh auth setup-git || exit /b 1
gh repo create Kr1sh69/inkline --private --source=. --remote=origin --push
if errorlevel 1 (echo Check the error above. No existing repository was overwritten. & pause & exit /b 1)
gh repo view Kr1sh69/inkline --json visibility,url
pause
