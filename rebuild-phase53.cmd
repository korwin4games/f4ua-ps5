@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not exist "%~dp0local\phase53-worktree\rebuild-phase53.cmd" (
    >&2 echo Missing Phase 5.3 builder at "%~dp0local\phase53-worktree\rebuild-phase53.cmd".
    exit /b 1
)
"%~dp0local\phase53-worktree\rebuild-phase53.cmd" %*
