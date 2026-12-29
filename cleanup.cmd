@echo off
rem --audit [ROOT] is read-only. All modes are handled by tools\cleanup.py.
setlocal EnableExtensions DisableDelayedExpansion
if not defined F4UA_PYTHON if exist "D:\Programs\Python3.10\python.exe" set "F4UA_PYTHON=D:\Programs\Python3.10\python.exe"
if not defined F4UA_PYTHON set "F4UA_PYTHON=python"
set "PYTHONUTF8=1"
"%F4UA_PYTHON%" -B "%~dp0tools\cleanup.py" %*
exit /b %errorlevel%
