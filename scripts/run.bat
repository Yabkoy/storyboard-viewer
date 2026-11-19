@echo off
rem Start storyboard-viewer straight from a source checkout (Windows).
rem
rem   scripts\run.bat path\to\Main.storyboard [options]      (you can also drop a .storyboard file onto this file)
rem
rem Uses the Python launcher "py" (or "python") when it already has Pillow; otherwise it creates a private
rem virtual environment in .venv and installs Pillow there.
setlocal
set "HERE=%~dp0.."
set "PY=py -3"
where py >nul 2>nul
if errorlevel 1 set "PY=python"

%PY% -c "import PIL" >nul 2>nul
if errorlevel 1 (
  if not exist "%HERE%\.venv\Scripts\python.exe" (
    echo Creating "%HERE%\.venv" and installing Pillow ...
    %PY% -m venv "%HERE%\.venv"
  )
  "%HERE%\.venv\Scripts\python.exe" -m pip install --quiet pillow
  set "PY="%HERE%\.venv\Scripts\python.exe""
)

set "PYTHONPATH=%HERE%\src;%PYTHONPATH%"
%PY% -m storyboard_viewer %*
endlocal
