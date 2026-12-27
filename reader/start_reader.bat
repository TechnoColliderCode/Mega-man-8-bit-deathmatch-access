@echo off
rem Start the MM8BDM Access NVDA reader.
rem Put this folder (reader) in the game folder or anywhere, and run this file
rem while playing. Pass the game folder as an argument if it is not the parent folder.
setlocal
set HERE=%~dp0
if "%~1"=="" (
  python "%HERE%mm8bdm_reader.py"
) else (
  python "%HERE%mm8bdm_reader.py" --dir "%~1"
)
endlocal
