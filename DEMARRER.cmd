@echo off
setlocal
cd /d "%~dp0"
if exist "%USERPROFILE%\anaconda3\python.exe" (
  "%USERPROFILE%\anaconda3\python.exe" launcher.py
) else (
  py -3 launcher.py
)
if errorlevel 1 (
  echo.
  echo Python 3.10 ou plus est necessaire. Lire LIRE-MOI.md.
  pause
)
