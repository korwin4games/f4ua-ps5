@echo off
setlocal EnableExtensions DisableDelayedExpansion
if /i "%~1"=="--platform" goto platform
if not "%~1"=="" if exist "%~dp0local\phase53-worktree\install.cmd" goto integration
if not defined F4UA_JAVA if exist "D:\Programs\java\jdk11\bin\java.exe" set "F4UA_JAVA=D:\Programs\java\jdk11\bin\java.exe"
if not defined F4UA_PYTHON if exist "D:\Programs\Python3.10\python.exe" set "F4UA_PYTHON=D:\Programs\Python3.10\python.exe"
if not defined F4UA_PYTHON set "F4UA_PYTHON=python"
set "PYTHONUTF8=1"
if "%~1"=="" goto creation
"%F4UA_PYTHON%" "%~dp0tools\project_build.py" --unified %*
exit /b %errorlevel%

:creation
"%F4UA_PYTHON%" "%~dp0tools\project_build.py" --builder tools.phase54 --install -- --platform all
exit /b %errorlevel%

:integration
"%~dp0local\phase53-worktree\install.cmd" %*

:platform
call "%~dp0build.cmd" install %*
exit /b %errorlevel%
