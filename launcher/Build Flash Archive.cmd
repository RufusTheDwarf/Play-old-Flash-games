@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0build.ps1" -NoPause %*
set "FLASHARCHIVE_BUILD_EXIT=%ERRORLEVEL%"
echo.
if "%FLASHARCHIVE_BUILD_EXIT%"=="0" (
    echo Build termine. Le journal est indique ci-dessus.
) else (
    echo Echec du build ^(code %FLASHARCHIVE_BUILD_EXIT%^). Consultez la sortie et le dossier logs.
)
pause
exit /b %FLASHARCHIVE_BUILD_EXIT%
