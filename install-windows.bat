@echo off
rem Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
rem Denmates installer for Windows: double click this file.
rem It runs the PowerShell part in the folder "install" beside it. What the installer says stands in
rem install\texts-windows.txt, in five languages.
rem Started from inside the zip file, Windows runs this one file alone and the rest is missing: so look first,
rem and say what to do. That one text stands here, in the computer's language (in all five when Windows does
rem not tell its language). Plain ASCII: cmd shows other letters wrongly, so the German, French, Italian and Spanish
rem lines here are written without special letters.
if not exist "%~dp0install\install-windows.ps1" goto :notunpacked
if not exist "%~dp0install\texts-windows.txt" goto :notunpacked
if not exist "%~dp0compose.yml" goto :notunpacked
if not exist "%~dp0IMAGE" goto :notunpacked
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install\install-windows.ps1" %*
set "DENCODE=%ERRORLEVEL%"
echo.
pause
exit /b %DENCODE%

:notunpacked
rem the computer's language, as in de-DE
set "DENLANG="
for /f "tokens=3" %%a in ('reg query "HKCU\Control Panel\International" /v LocaleName 2^>nul ^| findstr /i "LocaleName"') do set "DENLANG=%%a"
echo.
if not defined DENLANG goto :say_all
set "DENSAY=en"
if /i "%DENLANG:~0,2%"=="de" set "DENSAY=de"
if /i "%DENLANG:~0,2%"=="fr" set "DENSAY=fr"
if /i "%DENLANG:~0,2%"=="it" set "DENSAY=it"
if /i "%DENLANG:~0,2%"=="es" set "DENSAY=es"
call :say_%DENSAY%
goto :done

:say_all
call :say_de
call :say_fr
call :say_it
call :say_en
call :say_es

:done
pause
exit /b 1

:say_en
echo  Unpack the zip file first. Without that, the other files of Denmates are missing.
echo    1. Right-click the zip file and choose "Extract All".
echo    2. In the new folder, double click install-windows.bat.
echo.
goto :eof

:say_de
echo  Entpacke zuerst die Zip-Datei. Sonst fehlen die anderen Dateien von Denmates.
echo    1. Rechtsklick auf die Zip-Datei, dann "Alle extrahieren".
echo    2. Im neuen Ordner: Doppelklick auf install-windows.bat.
echo.
goto :eof

:say_fr
echo  Extrayez d'abord le fichier zip. Sans cela, il manque les autres fichiers de Denmates.
echo    1. Clic droit sur le fichier zip, puis "Extraire tout".
echo    2. Dans le nouveau dossier, double-cliquez sur install-windows.bat.
echo.
goto :eof

:say_it
echo  Prima estrai il file zip. Senza questo passo mancano gli altri file di Denmates.
echo    1. Clic destro sul file zip, poi "Estrai tutto".
echo    2. Nella nuova cartella, doppio clic su install-windows.bat.
echo.
goto :eof

:say_es
echo  Descomprime primero el archivo zip. Si no, faltan los otros archivos de Denmates.
echo    1. Clic derecho en el archivo zip y luego "Extraer todo".
echo    2. En la carpeta nueva, haz doble clic en install-windows.bat.
echo.
goto :eof
