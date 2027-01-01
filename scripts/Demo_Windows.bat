@echo off
setlocal DisableDelayedExpansion
call "%~dp0Start_Windows.bat" --demo %*
exit /b %errorlevel%
