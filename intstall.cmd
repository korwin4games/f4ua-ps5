@echo off
setlocal EnableExtensions DisableDelayedExpansion
if exist "%~dp0local\phase53-worktree\install.cmd" (
    if "%~1"=="" goto retail
    if /i "%~1"=="--install" if "%~3"=="" goto retail
)
if not defined F4UA_PYTHON if exist "D:\Programs\Python3.10\python.exe" set "F4UA_PYTHON=D:\Programs\Python3.10\python.exe"
if not defined F4UA_PYTHON set "F4UA_PYTHON=python"
set "PYTHONUTF8=1"
"%F4UA_PYTHON%" "%~dp0tools\project_build.py" %*
exit /b %errorlevel%

:retail
"%~dp0install.cmd" %*
