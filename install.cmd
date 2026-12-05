@echo off
setlocal EnableExtensions DisableDelayedExpansion
if exist "%~dp0local\phase53-worktree\install.cmd" goto integration
if not exist "%~dp0tools\phase53.py" (
    >&2 echo Missing Phase 5.3 installer at "%~dp0local\phase53-worktree\install.cmd".
    exit /b 1
)
if not defined F4UA_JAVA if exist "D:\Programs\java\jdk11\bin\java.exe" set "F4UA_JAVA=D:\Programs\java\jdk11\bin\java.exe"
"%~dp0intstall.cmd" --unified %*

:integration
"%~dp0local\phase53-worktree\install.cmd" %*
