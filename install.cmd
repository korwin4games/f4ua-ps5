@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not exist "%~dp0local\phase53-worktree\install.cmd" (
    >&2 echo Missing Phase 5.3 installer at "%~dp0local\phase53-worktree\install.cmd".
    exit /b 1
)
"%~dp0local\phase53-worktree\install.cmd" %*
