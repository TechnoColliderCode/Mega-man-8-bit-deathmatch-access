@echo off
rem Install MM8BDM Access into a Mega Man 8-Bit Deathmatch folder.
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
copy /Y "%HERE%dist\mm8bdm_access.pk3" "%GAME%\postload\mm8bdm_access.pk3"
copy /Y "%HERE%accessibility\autoexec.cfg" "%GAME%\autoexec.cfg"
if not exist "%GAME%\access_reader" mkdir "%GAME%\access_reader"
copy /Y "%HERE%reader\mm8bdm_reader.py" "%GAME%\access_reader\"
copy /Y "%HERE%reader\menu_reader.py" "%GAME%\access_reader\"
copy /Y "%HERE%reader\menu_ocr.ps1" "%GAME%\access_reader\"
copy /Y "%HERE%reader\start_reader.bat" "%GAME%\access_reader\"
copy /Y "%HERE%reader\nvdaControllerClient64.dll" "%GAME%\access_reader\"
copy /Y "%HERE%play_with_nvda.bat" "%GAME%\Play MM8BDM with NVDA.bat"
echo.
echo Installed MM8BDM Access into "%GAME%".
echo To play: start NVDA, then run "Play MM8BDM with NVDA.bat" in the game folder.
echo Already have the game open? Run "access_reader\start_reader.bat" instead.
endlocal
