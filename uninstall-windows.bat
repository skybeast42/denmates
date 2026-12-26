@echo off
rem Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
rem Remove Denmates from this computer: double click this file.
rem It runs the PowerShell part in the folder "install" beside it, which says what it removes and what it leaves.
rem The folder of your Mates (DENMATES) is never deleted.
rem The one text here comes in the computer's language (in all five when Windows does not tell its language).
rem Plain ASCII, as in install-windows.bat: without special letters.
set "DENHERE=%~dp0"
if not exist "%DENHERE%install\uninstall-windows.ps1" goto :incomplete
if not exist "%DENHERE%install\texts-windows.txt" goto :incomplete
goto :run

:incomplete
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
echo  The folder "install" beside this file is not complete. Start uninstall-windows.bat in the folder you unpacked.
echo.
goto :eof

:say_de
echo  Der Ordner "install" neben dieser Datei ist nicht komplett. Starte uninstall-windows.bat im entpackten Ordner.
echo.
goto :eof

:say_fr
echo  Il manque une partie du dossier "install". Lancez uninstall-windows.bat dans le dossier extrait du fichier zip.
echo.
goto :eof

:say_it
echo  Manca una parte della cartella "install" accanto a questo file. Avvia uninstall-windows.bat nella cartella estratta.
echo.
goto :eof

:say_es
echo  Falta una parte de la carpeta "install" junto a este archivo. Inicia uninstall-windows.bat en la carpeta descomprimida.
echo.
goto :eof

:run
rem Work from another folder: Windows cannot remove a folder that a running program stands in.
rem The next line is the last one on purpose: the PowerShell part may remove this very file.
cd /d "%TEMP%"
powershell -NoProfile -ExecutionPolicy Bypass -File "%DENHERE%install\uninstall-windows.ps1" %*
