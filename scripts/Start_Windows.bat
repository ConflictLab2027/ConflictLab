@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0.." || exit /b 1
if exist "%USERPROFILE%\anaconda3\condabin\conda.bat" set "PATH=%USERPROFILE%\anaconda3\condabin;%PATH%"
if exist "%USERPROFILE%\miniconda3\condabin\conda.bat" set "PATH=%USERPROFILE%\miniconda3\condabin;%PATH%"
set "CL_ENV="
if exist "%USERPROFILE%\anaconda3\envs\conflictlab\python.exe" set "CL_ENV=%USERPROFILE%\anaconda3\envs\conflictlab"
if exist "%USERPROFILE%\miniconda3\envs\conflictlab\python.exe" set "CL_ENV=%USERPROFILE%\miniconda3\envs\conflictlab"
if /i "%CONDA_DEFAULT_ENV%"=="conflictlab" if exist "%CONDA_PREFIX%\python.exe" set "CL_ENV=%CONDA_PREFIX%"
if defined CL_ENV goto found
call conda activate conflictlab
if errorlevel 1 goto failed
set "CL_ENV=%CONDA_PREFIX%"
:found
set "PATH=%CL_ENV%;%CL_ENV%\Library\bin;%CL_ENV%\Scripts;%PATH%"
"%CL_ENV%\python.exe" -B -m scripts.windows %*
if errorlevel 1 goto failed
exit /b 0
:failed
echo Startup failed. Check the installation guide and the error above.
if "%~1"=="" pause
exit /b 1
