@echo off
chcp 65001 >nul 2>nul
setlocal enabledelayedexpansion
cd /d "%~dp0"
title Wesam

set "ROOT=%CD%"
set "PYDIR=%ROOT%\runtime\python"
set "PY=%PYDIR%\python.exe"
set "FFDIR=%ROOT%\runtime\ffmpeg"
set "FF=%FFDIR%\bin\ffmpeg.exe"
set "DL=%ROOT%\runtime\_downloads"
set "OKMARK=%ROOT%\runtime\setup-ok.txt"
set "PY_URL=https://www.python.org/ftp/python/3.11.9/python-3.11.9-embed-amd64.zip"
set "PIP_URL=https://bootstrap.pypa.io/get-pip.py"
set "FF_URL=https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"

echo.
echo  ============================================
echo   وسام - تشغيل على ويندوز
echo   Wesam - Windows launcher
echo  ============================================
echo.

if not exist "%ROOT%\run.py" (
  echo  [خطأ] شغّل الملف ده من جوه مجلد وسام نفسه.
  echo  [ERROR] Put this file inside the Wesam folder and run it from there.
  goto :end_fail
)

where curl.exe >nul 2>nul
if errorlevel 1 goto :end_old_windows
where tar.exe >nul 2>nul
if errorlevel 1 goto :end_old_windows

if not exist "%ROOT%\runtime" mkdir "%ROOT%\runtime" >nul 2>nul
if not exist "%DL%" mkdir "%DL%" >nul 2>nul

REM ---------- 1. Python runtime + packages ----------
if exist "%PY%" if exist "%OKMARK%" goto :python_ready

echo  [1/3] تجهيز بايثون والمكونات - أول مرة بس
echo        Setting up Python and the app packages - first run only
echo.

if exist "%PY%" goto :install_packages

echo        تنزيل بايثون 3.11 - حوالي 11 ميجا
echo        Downloading Python 3.11 - about 11 MB
call :download "%PY_URL%" "%DL%\python.zip" "Python"
if errorlevel 2 goto :end_blocked
if errorlevel 1 goto :end_fail
if not exist "%PYDIR%" mkdir "%PYDIR%" >nul 2>nul
echo        فك الضغط... / Extracting...
tar -xf "%DL%\python.zip" -C "%PYDIR%"
if errorlevel 1 goto :end_blocked
echo.
echo  [خطأ] التنزيل قطع قبل ما يخلص - الملف ناقص.
echo         غالبًا مضاد الفيروسات أو الشبكة وقفت التنزيل.
echo  [ERROR] The download stopped before finishing - the file is incomplete.
echo          Antivirus or the network most likely blocked it.
echo  الحل: جرب تاني، أو استخدم طريقة التركيب اليدوية في INSTALL.md
echo  Fix: try again, or use the manual install in INSTALL.md
goto :end_fail

:end_extract
if not exist "%PY%" goto :end_av
del /q "%DL%\python.zip" >nul 2>nul
>> "%PYDIR%\python311._pth" echo Lib\site-packages
>> "%PYDIR%\python311._pth" echo import site

echo        تجهيز pip... / Preparing pip...
call :download "%PIP_URL%" "%DL%\get-pip.py" "pip"
if errorlevel 2 goto :end_blocked
if errorlevel 1 goto :end_fail
"%PY%" "%DL%\get-pip.py" --no-warn-script-location --disable-pip-version-check
if errorlevel 1 goto :end_pip

:install_packages
echo.
echo        تثبيت مكونات البرنامج - ممكن تاخد دقيقتين
echo        Installing app packages - this can take a couple of minutes
"%PY%" -m pip install --no-warn-script-location --disable-pip-version-check -r "%ROOT%\requirements-windows.txt"
if errorlevel 1 goto :end_pip
echo ok > "%OKMARK%"

:python_ready
echo  [1/3] بايثون والمكونات: جاهزة
echo        Python and packages: ready

REM ---------- 2. FFmpeg ----------
if exist "%FF%" goto :ffmpeg_ready
echo  [2/3] تنزيل FFmpeg - حوالي 120 ميجا، استنى شوية
echo        Downloading FFmpeg - about 120 MB, please wait
call :download "%FF_URL%" "%DL%\ffmpeg.zip" "FFmpeg"
if errorlevel 2 goto :end_blocked
if errorlevel 1 goto :end_fail
echo        فك الضغط... / Extracting...
if exist "%DL%\ff" rmdir /s /q "%DL%\ff" >nul 2>nul
mkdir "%DL%\ff" >nul 2>nul
tar -xf "%DL%\ffmpeg.zip" -C "%DL%\ff"
if errorlevel 1 goto :end_blocked
echo.
echo  [خطأ] التنزيل قطع قبل ما يخلص - الملف ناقص.
echo         غالبًا مضاد الفيروسات أو الشبكة وقفت التنزيل.
echo  [ERROR] The download stopped before finishing - the file is incomplete.
echo          Antivirus or the network most likely blocked it.
echo  الحل: جرب تاني، أو استخدم طريقة التركيب اليدوية في INSTALL.md
echo  Fix: try again, or use the manual install in INSTALL.md
goto :end_fail

:end_extract
set "INNER="
for /d %%D in ("%DL%\ff\*") do set "INNER=%%~fD"
if not exist "%FFDIR%\bin" mkdir "%FFDIR%\bin" >nul 2>nul
if defined INNER if exist "!INNER!\bin\ffmpeg.exe" copy /y "!INNER!\bin\ffmpeg.exe" "%FFDIR%\bin\" >nul 2>nul
if defined INNER if exist "!INNER!\bin\ffprobe.exe" copy /y "!INNER!\bin\ffprobe.exe" "%FFDIR%\bin\" >nul 2>nul
if not exist "%FF%" goto :end_av
rmdir /s /q "%DL%\ff" >nul 2>nul
del /q "%DL%\ffmpeg.zip" >nul 2>nul

:ffmpeg_ready
echo  [2/3] FFmpeg: جاهز
echo        FFmpeg: ready

REM ---------- 3. Start ----------
echo  [3/3] تشغيل البرنامج وفتح المتصفح على 127.0.0.1:8000
echo        Starting Wesam and opening http://127.0.0.1:8000
echo.
set "PATH=%FFDIR%\bin;%PATH%"
"%PY%" "%ROOT%\run.py"
if errorlevel 1 goto :end_runtime
exit /b 0

REM ---------- download helper: %1 url, %2 target, %3 label ----------
:download
if exist "%~2" del /q "%~2" >nul 2>nul
curl.exe -L --fail --retry 2 --retry-delay 2 --connect-timeout 20 -o "%~2" "%~1"
if errorlevel 1 exit /b 1
set "SIZE=0"
for %%A in ("%~2") do set "SIZE=%%~zA"
if not defined SIZE exit /b 1
if !SIZE! LSS 100000 exit /b 2
exit /b 0

:end_old_windows
echo.
echo  [خطأ] نسخة ويندوز قديمة: أدوات curl و tar مش موجودة.
echo         محتاج ويندوز 10 إصدار 1803 أو أحدث.
echo  [ERROR] This Windows is too old: curl.exe and tar.exe are missing.
echo          Windows 10 version 1803 or newer is required.
echo  البديل: طريقة التركيب اليدوية في INSTALL.md
echo  Alternative: the manual install in INSTALL.md
goto :end_fail

:end_av
echo.
echo  [خطأ] الملفات مش موجودة بعد فك الضغط.
echo         غالبًا مضاد الفيروسات عزل python.exe أو ffmpeg.exe.
echo  [ERROR] Files are missing after extraction.
echo          Antivirus most likely quarantined python.exe or ffmpeg.exe.
echo.
echo  الحل: افتح Windows Security ثم Protection history واسمح بالملفات،
echo        أو استخدم طريقة التركيب اليدوية في INSTALL.md
echo  Fix: open Windows Security ^> Protection history and allow the files,
echo       or use the manual install in INSTALL.md
goto :end_fail

:end_blocked
echo.
echo  [خطأ] التنزيل قطع قبل ما يخلص - الملف ناقص.
echo         غالبًا مضاد الفيروسات أو الشبكة وقفت التنزيل.
echo  [ERROR] The download stopped before finishing - the file is incomplete.
echo          Antivirus or the network most likely blocked it.
echo  الحل: جرب تاني، أو استخدم طريقة التركيب اليدوية في INSTALL.md
echo  Fix: try again, or use the manual install in INSTALL.md
goto :end_fail

:end_extract
echo.
echo  [خطأ] فك الضغط فشل. جرب تاني، ولو نفس الحكاية استخدم التركيب اليدوي في INSTALL.md
echo  [ERROR] Extraction failed. Try again, or use the manual install in INSTALL.md
goto :end_fail

:end_pip
echo.
echo  [خطأ] تثبيت المكونات فشل.
echo         اتأكد إن النت شغال وجرب تاني، أو استخدم التركيب اليدوي في INSTALL.md
echo  [ERROR] Installing the app packages failed.
echo          Check the connection and run again, or use the manual install in INSTALL.md
goto :end_fail

:end_runtime
echo.
echo  [خطأ] البرنامج وقف.
echo         لو الرسالة فوق بتقول إن المنفذ مشغول، فيه نسخة تانية شغالة - اقفلها وجرب تاني.
echo  [ERROR] Wesam stopped.
echo          If the message above says the port is in use, close the other copy and run again.
goto :end_fail

:end_fail
echo.
pause
exit /b 1
