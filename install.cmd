@echo off
setlocal EnableExtensions DisableDelayedExpansion
if /i "%~1"=="--platform" goto platform
if exist "%~dp0local\phase53-worktree\install.cmd" goto integration
if not exist "%~dp0tools\phase53.py" (
    >&2 echo Missing Phase 5.3 installer at "%~dp0local\phase53-worktree\install.cmd".
    exit /b 1
)
if not defined F4UA_JAVA if exist "D:\Programs\java\jdk11\bin\java.exe" set "F4UA_JAVA=D:\Programs\java\jdk11\bin\java.exe"
if not defined F4UA_PYTHON if exist "D:\Programs\Python3.10\python.exe" set "F4UA_PYTHON=D:\Programs\Python3.10\python.exe"
if not defined F4UA_PYTHON set "F4UA_PYTHON=python"
set "PYTHONUTF8=1"
"%F4UA_PYTHON%" "%~dp0tools\project_build.py" --unified %*
exit /b %errorlevel%

:integration
"%~dp0local\phase53-worktree\install.cmd" %*

:platform
call "%~dp0build.cmd" install %*
exit /b %errorlevel%
