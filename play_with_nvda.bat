@echo off
rem Start the NVDA reader (hidden) and then the MM8BDM launcher.
rem Keep this file in the MM8BDM game folder (install.bat puts it there).
setlocal
set GAME=%~dp0
start "" pythonw "%GAME%access_reader\mm8bdm_reader.py" --dir "%GAME%"
start "" "%GAME%Mega Man 8-Bit Deathmatch.exe"
endlocal
