@echo off
setlocal EnableExtensions DisableDelayedExpansion
if exist "%~dp0local\phase53-worktree\rebuild-phase53.cmd" goto integration
pushd "%~dp0" || exit /b 1
if not defined F4UA_PYTHON if exist "D:\Programs\Python3.10\python.exe" set "F4UA_PYTHON=D:\Programs\Python3.10\python.exe"
if not defined F4UA_PYTHON set "F4UA_PYTHON=python"
if not defined F4UA_JAVA if exist "D:\Programs\java\jdk11\bin\java.exe" set "F4UA_JAVA=D:\Programs\java\jdk11\bin\java.exe"
set "PYTHONUTF8=1"
if not "%~1"=="" goto action
"%F4UA_PYTHON%" -m tools.phase53 build
if errorlevel 1 goto done
"%F4UA_PYTHON%" -m tools.phase53 verify
goto done
:action
"%F4UA_PYTHON%" -m tools.phase53 %*
:done
set "result=%errorlevel%"
popd
exit /b %result%

:integration
"%~dp0local\phase53-worktree\rebuild-phase53.cmd" %*
