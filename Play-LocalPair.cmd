@echo off
setlocal
cd /d "%~dp0Builds\LocalPair" || goto missing
if not exist Marmot.exe goto missing
start "" Marmot.exe -marmotHost -screen-fullscreen 0 -screen-width 800 -screen-height 500 -logFile host.log
start "" Marmot.exe -marmotGuest -screen-fullscreen 0 -screen-width 800 -screen-height 500 -logFile guest.log
exit /b
:missing
echo In Unity, choose Tools / Marmot / Build Local Pair (Windows) first.
pause
