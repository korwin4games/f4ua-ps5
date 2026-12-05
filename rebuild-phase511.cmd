@echo off
setlocal EnableExtensions DisableDelayedExpansion

set "default_data=D:\Games\Steam\steamapps\common\Fallout 4\Data"
set "install_dir="
set "rebuild_steps=build verify"
if not "%~1"=="" (
    if /i not "%~1"=="--install" goto :usage
    if not "%~3"=="" goto :usage
    set "install_dir=%default_data%"
    if not "%~2"=="" set "install_dir=%~f2"
    set "rebuild_steps=build"
)

if not defined F4UA_PYTHON if exist "D:\Programs\Python3.10\python.exe" set "F4UA_PYTHON=D:\Programs\Python3.10\python.exe"
if not defined F4UA_PYTHON set "F4UA_PYTHON=python"
if not defined F4UA_DATA set "F4UA_DATA=%default_data%"
if not defined F4UA_ARCHIVE if exist "%~dp0..\F4UA.7z" set "F4UA_ARCHIVE=%~dp0..\F4UA.7z"
if not defined F4UA_ARCHIVE set "F4UA_ARCHIVE=D:\projects\fallout4\F4UA.7z"
if not defined F4UA_MASTER set "F4UA_MASTER=%F4UA_DATA%\Fallout4.esm"
if not defined F4UA_TEMPLATE set "F4UA_TEMPLATE=%F4UA_DATA%\F4UAProbeTemplate.esp"
set "PYTHONUTF8=1"

pushd "%~dp0" || exit /b 1
for %%S in (%rebuild_steps%) do (
    echo [Phase 5.1.1] %%S
    "%F4UA_PYTHON%" -m tools.base_port %%S --fix-game-warnings --archive "%F4UA_ARCHIVE%"
    if errorlevel 1 goto :failed
)

echo [Phase 5.1.1] Running regression tests
"%F4UA_PYTHON%" -m unittest discover -s tests -v
if errorlevel 1 goto :failed

if defined install_dir (
    echo [Phase 5.1.1] Verifying and installing in "%install_dir%"
    "%F4UA_PYTHON%" -m tools.base_port install --fix-game-warnings --archive "%F4UA_ARCHIVE%" --install-to "%install_dir%\."
    if errorlevel 1 goto :failed
)

echo Verified artifacts in "%~dp0build\phase511"
popd
exit /b 0

:failed
set "rebuild_status=%errorlevel%"
popd
exit /b %rebuild_status%

:usage
echo Usage: %~nx0 [--install [Data-directory]] 1>&2
exit /b 2
