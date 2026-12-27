@echo off
rem Install the MM8BDM Access mod (PK3 only) into a Mega Man 8-Bit Deathmatch folder.
rem Usage:  install.bat "C:\path\to\Mega Man 8-Bit Deathmatch"
rem Default: %USERPROFILE%\OneDrive\Desktop\Mega Man 8-Bit Deathmatch
setlocal
set HERE=%~dp0
set GAME=%~1
if "%GAME%"=="" set GAME=%USERPROFILE%\OneDrive\Desktop\Mega Man 8-Bit Deathmatch
if not exist "%GAME%\zandronum.exe" (
  echo Could not find zandronum.exe in "%GAME%".
  echo Run: install.bat "C:\path\to\Mega Man 8-Bit Deathmatch"
  exit /b 1
)
if not exist "%GAME%\postload" mkdir "%GAME%\postload"
copy /Y "%HERE%dist\mm8bdm_access.pk3" "%GAME%\postload\mm8bdm_access.pk3" >/dev/null
echo Installed mm8bdm_access.pk3 into "%GAME%\postload".
echo Start the game. The mod loads by itself.
endlocal
