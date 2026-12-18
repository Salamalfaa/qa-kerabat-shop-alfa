@echo off
setlocal EnableExtensions
title Toko Kerabat - Laravel Local Dashboard
color 0B

cd /d "%~dp0"
set "PROJECT_DIR=%CD%"
set "APP_URL=http://localhost:8000/"
set "MAILPIT_DIR=C:\laragon\bin\mailpit"
set "MAILPIT_EXE=%MAILPIT_DIR%\mailpit.exe"

if not exist "%PROJECT_DIR%\artisan" (
    echo [ERROR] File artisan tidak ditemukan di "%PROJECT_DIR%".
    pause
    exit /b 1
)

where.exe php.exe >nul 2>&1
if errorlevel 1 (
    echo [ERROR] PHP tidak ditemukan di PATH. Pastikan PHP Laragon aktif.
    pause
    exit /b 1
)

if not exist "%MAILPIT_EXE%" (
    echo [ERROR] Mailpit tidak ditemukan: "%MAILPIT_EXE%".
    pause
    exit /b 1
)

:DASHBOARD
cls
echo ============================================================
echo              TOKO KERABAT - LOCAL DASHBOARD
echo ============================================================
echo Project : %PROJECT_DIR%
echo Waktu   : %DATE% %TIME%
echo.
echo ---------------- INFORMASI LARAVEL -------------------------
php artisan about --no-ansi
if errorlevel 1 (
    echo.
    echo [ERROR] Laravel gagal membaca informasi aplikasi.
    pause
    exit /b 1
)

echo.
echo ---------------- INFORMASI RUNTIME -------------------------
where.exe php.exe
php -v | findstr /B /C:"PHP "
where.exe composer.bat >nul 2>&1
if not errorlevel 1 call composer --version --no-ansi
where.exe node.exe >nul 2>&1
if not errorlevel 1 node --version
where.exe npm.cmd >nul 2>&1
if not errorlevel 1 call npm --version
if exist "%PROJECT_DIR%\public\build\manifest.json" (
    echo Frontend assets: Vite build tersedia
) else (
    echo Frontend assets: Vite build belum ditemukan
)
echo Laravel log file: %PROJECT_DIR%\storage\logs\laravel.log
echo.
echo ---------------- STATUS LAYANAN ----------------------------
call :SHOW_STATUS
echo.
echo [1] Jalankan / cek Laravel dan Mailpit
echo [2] Refresh dashboard
echo [3] Keluar
choice /C 123 /N /M "Pilih menu [1-3]: "
if errorlevel 3 goto EXIT
if errorlevel 2 goto DASHBOARD
if errorlevel 1 goto START_SERVICES

:START_SERVICES
set "START_FAILED=0"
call :START_LARAVEL
if errorlevel 1 set "START_FAILED=1"
call :START_MAILPIT
if errorlevel 1 set "START_FAILED=1"
if "%START_FAILED%"=="1" goto START_FAILED
start "" "%APP_URL%"
start "" "http://127.0.0.1:8025/"
goto DASHBOARD

:START_FAILED
echo.
echo [ERROR] Tidak semua layanan berhasil dijalankan.
echo Baca pesan pada dashboard atau log di tab terminal terkait.
pause
goto DASHBOARD

:START_LARAVEL
call :CHECK_LARAVEL
if not errorlevel 1 (
    echo Laravel sudah aktif di %APP_URL%
    exit /b 0
)

netstat -ano -p tcp | findstr /R /C:":8000 .*LISTENING" >nul
if not errorlevel 1 (
    echo [ERROR] Port 8000 dipakai, tetapi aplikasi tidak merespons.
    exit /b 1
)

echo Membuka Laravel di tab terminal: php artisan serve --host=127.0.0.1 --port=8000
where.exe wt.exe >nul 2>&1
if errorlevel 1 (
    start "Laravel Server" /D "%PROJECT_DIR%" cmd.exe /k "php artisan serve --host=127.0.0.1 --port=8000"
) else (
    start "" wt.exe -w 0 new-tab -d "%PROJECT_DIR%" cmd.exe /k php artisan serve --host=127.0.0.1 --port=8000
)

call :WAIT_FOR_LARAVEL
if errorlevel 1 (
    echo [ERROR] Laravel belum merespons di port 8000.
    echo Periksa tab Laravel dan "%PROJECT_DIR%\storage\logs\laravel.log".
    exit /b 1
)

echo Laravel aktif: %APP_URL%
exit /b 0

:START_MAILPIT
call :CHECK_MAILPIT
if not errorlevel 1 (
    echo Mailpit sudah aktif di http://127.0.0.1:8025/
    exit /b 0
)

netstat -ano -p tcp | findstr /R /C:":8025 .*LISTENING" /C:":1025 .*LISTENING" >nul
if not errorlevel 1 (
    echo [ERROR] Port Mailpit 8025 atau 1025 dipakai, tetapi Mailpit tidak merespons.
    exit /b 1
)

echo Membuka Mailpit di tab terminal baru...
where.exe wt.exe >nul 2>&1
if errorlevel 1 (
    start "Mailpit" /D "%MAILPIT_DIR%" cmd.exe /k mailpit.exe
) else (
    start "" wt.exe -w 0 new-tab -d "%MAILPIT_DIR%" cmd.exe /k mailpit.exe
)

call :WAIT_FOR_MAILPIT
if errorlevel 1 (
    echo [ERROR] Mailpit belum merespons. Periksa tab Mailpit.
    exit /b 1
)

echo Mailpit UI aktif: http://127.0.0.1:8025/
echo Mailpit SMTP aktif: 127.0.0.1:1025
exit /b 0

:SHOW_STATUS
call :CHECK_LARAVEL
if errorlevel 1 (
    echo Laravel : BELUM AKTIF - %APP_URL%
) else (
    echo Laravel : AKTIF - %APP_URL%
)
call :CHECK_MAILPIT
if errorlevel 1 (
    echo Mailpit : BELUM AKTIF - UI 8025 / SMTP 1025
) else (
    echo Mailpit : AKTIF - UI http://127.0.0.1:8025/ ; SMTP 127.0.0.1:1025
)
exit /b 0

:CHECK_LARAVEL
curl.exe --silent --fail --max-time 3 http://127.0.0.1:8000/ | findstr /I /C:"Toko Kerabat" >nul
exit /b %errorlevel%

:WAIT_FOR_LARAVEL
for /L %%I in (1,1,30) do (
    call :CHECK_LARAVEL
    if not errorlevel 1 exit /b 0
    timeout /t 1 /nobreak >nul
)
exit /b 1

:CHECK_MAILPIT
curl.exe --silent --output NUL --write-out "%%{http_code}" --max-time 3 http://127.0.0.1:8025/ | findstr /R /C:"^200$" >nul
if errorlevel 1 exit /b 1
netstat -ano -p tcp | findstr /R /C:":1025 .*LISTENING" >nul
exit /b %errorlevel%

:WAIT_FOR_MAILPIT
for /L %%I in (1,1,20) do (
    call :CHECK_MAILPIT
    if not errorlevel 1 exit /b 0
    timeout /t 1 /nobreak >nul
)
exit /b 1

:EXIT
exit /b 0
