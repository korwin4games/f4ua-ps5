@echo off
setlocal EnableExtensions DisableDelayedExpansion
if not defined F4UA_JAVA if exist "D:\Programs\java\jdk11\bin\java.exe" set "F4UA_JAVA=D:\Programs\java\jdk11\bin\java.exe"
"%~dp0intstall.cmd" --unified %*
