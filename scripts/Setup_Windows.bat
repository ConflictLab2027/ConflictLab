@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0.." || exit /b 1
if exist "%USERPROFILE%\anaconda3\condabin\conda.bat" set "PATH=%USERPROFILE%\anaconda3\condabin;%PATH%"
if exist "%USERPROFILE%\miniconda3\condabin\conda.bat" set "PATH=%USERPROFILE%\miniconda3\condabin;%PATH%"
where git >nul 2>&1 || goto failed
set "CL_ENV="
if exist "%USERPROFILE%\anaconda3\envs\conflictlab\python.exe" set "CL_ENV=%USERPROFILE%\anaconda3\envs\conflictlab"
if exist "%USERPROFILE%\miniconda3\envs\conflictlab\python.exe" set "CL_ENV=%USERPROFILE%\miniconda3\envs\conflictlab"
if /i "%CONDA_DEFAULT_ENV%"=="conflictlab" if exist "%CONDA_PREFIX%\python.exe" set "CL_ENV=%CONDA_PREFIX%"
if defined CL_ENV goto found
where conda >nul 2>&1 || goto failed
call conda activate conflictlab
if not errorlevel 1 goto activated
if /i not "%~1"=="--install" goto missing
call conda create -n conflictlab python=3.12 -y
if errorlevel 1 goto failed
call conda activate conflictlab
if errorlevel 1 goto failed
"%CONDA_PREFIX%\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:activated
set "CL_ENV=%CONDA_PREFIX%"
:found
set "PATH=%CL_ENV%;%CL_ENV%\Library\bin;%CL_ENV%\Scripts;%PATH%"
"%CL_ENV%\python.exe" -B -m pip check
if errorlevel 1 goto failed
"%CL_ENV%\python.exe" -B -m scripts.windows --check
if errorlevel 1 goto failed
echo Setup verified. Run scripts\Start_Windows.bat or scripts\Demo_Windows.bat
if "%~1"=="" pause
exit /b 0
:missing
echo No conflictlab environment. Use Setup_Windows.bat --install to create one.
:failed
echo Setup failed. Check Conda, Git and the installation guide.
if "%~1"=="" pause
exit /b 1
