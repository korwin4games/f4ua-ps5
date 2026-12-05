@echo off
setlocal EnableExtensions DisableDelayedExpansion
pushd "%~dp0" || exit /b 1
if not defined F4UA_PYTHON if exist "D:\Programs\Python3.10\python.exe" set "F4UA_PYTHON=D:\Programs\Python3.10\python.exe"
if not defined F4UA_PYTHON set "F4UA_PYTHON=python"
set "PYTHONUTF8=1"
if not "%~1"=="" goto selected
"%F4UA_PYTHON%" -m tools.phase54 build --platform all
goto done
:selected
"%F4UA_PYTHON%" -m tools.phase54 %*
:done
set "result=%errorlevel%"
popd
exit /b %result%
