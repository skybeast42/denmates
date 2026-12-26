# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Remove Denmates from this computer. Started by uninstall-windows.bat (double click).
#   Options: -All (also delete the sign-ins and keys)   -Yes (ask nothing)
# It stops and removes the box, its images (every version's), its program files and the desktop shortcut, and
# says what it leaves. When Docker does not start or the box stays in Docker, it says so and removes nothing
# more: start it again then.
# The folder of your Mates (DENMATES) is never deleted.
# It speaks the language Denmates was installed with (German, French, Italian, English or Spanish), else the computer's.
# What it says stands in texts-windows.txt beside this file, which is read as UTF-8 by name.
# This file itself is plain ASCII on purpose: Windows PowerShell 5 reads a script without a byte order mark in
# the computer's own code page, and other letters in it would come out wrong.
param([switch]$All, [switch]$Yes)

$Here   = Split-Path -Parent $PSScriptRoot
$AppDir = Join-Path $env:LOCALAPPDATA "DEN"

# ---- what this file says: T "key" gives the text in the language $TextLang (de, fr, it, en or es)
$Texts    = @{}
$TextLang = "en"
function LangCode($name) {
    # de, fr, it, en or es for one of the five languages, however it is named or spelled (Deutsch, german, de, de-DE);
    # empty for any other language. Whole names only: Esperanto is not Spanish. The same names as in the shell
    # files (.* stands where a special letter may be; -match does not mind capitals).
    $n = "$name".Trim()
    if ($n -match '^(de|de[-_.@].*|deutsch|german|allemand|alem.*n)$') { return "de" }
    if ($n -match '^(fr|fr[-_.@].*|fran.*ais|french|franz.*sisch|franc.*s)$') { return "fr" }
    if ($n -match '^(it|it[-_.@].*|italiano|italian|italienisch|italien)$') { return "it" }
    if ($n -match '^(es|es[-_.@].*|espa.*ol|spanish|spanisch|espagnol|castellano)$') { return "es" }
    if ($n -match '^(en|en[-_.@].*|english|englisch|anglais|ingl.*s)$') { return "en" }
    return ""
}
function Speak($name) {
    # from here on in that language; English when it is none of the five
    $c = LangCode $name
    if ($c) { $script:TextLang = $c } else { $script:TextLang = "en" }
}
function T($key, $gaps = @{}) {
    $s = $Texts[$key + "|" + $TextLang]
    if (-not $s) { $s = $Texts[$key + "|en"] }
    if (-not $s) { return "" }
    foreach ($g in $gaps.Keys) { $s = $s.Replace("{" + $g + "}", [string]$gaps[$g]) }
    return $s
}
function IsYes($a) { return ("$a".Trim() -match "^[yjos]") }   # yes, ja, oui, si (Spanish and Italian)
$Culture  = (Get-Culture).Name   # the computer's language, as in de-DE
$TextFile = Join-Path $PSScriptRoot "texts-windows.txt"
if (-not (Test-Path -LiteralPath $TextFile)) {
    # the one sentence that cannot come from that file: without special letters, as in uninstall-windows.bat
    $missing = @{
        en = "A file of Denmates is missing: install\texts-windows.txt. Start uninstall-windows.bat in the folder you unpacked."
        de = "Eine Datei von Denmates fehlt: install\texts-windows.txt. Starte uninstall-windows.bat im entpackten Ordner."
        fr = "Il manque un fichier de Denmates : install\texts-windows.txt. Lancez uninstall-windows.bat dans le dossier extrait du fichier zip."
        it = "Manca un file di Denmates: install\texts-windows.txt. Avvia uninstall-windows.bat nella cartella estratta."
        es = "Falta un archivo de Denmates: install\texts-windows.txt. Inicia uninstall-windows.bat en la carpeta descomprimida."
    }
    $c = LangCode $Culture
    if (-not $c) { $c = "en" }
    Write-Host $missing[$c]
    exit 1
}
foreach ($row in [IO.File]::ReadAllLines($TextFile, [Text.Encoding]::UTF8)) {
    $part = $row.Split([char[]]"|", 3)
    if ($part.Length -eq 3 -and -not $row.StartsWith("#")) { $Texts[$part[0] + "|" + $part[1]] = $part[2] }
}

function DockerOk { cmd /c "docker info >nul 2>&1"; return ($LASTEXITCODE -eq 0) }
function OldEnv($name) {
    $f = Join-Path $AppDir ".env"
    if (Test-Path $f) { foreach ($l in [IO.File]::ReadAllLines($f)) { if ($l.StartsWith("$name=")) { return $l.Substring($name.Length + 1) } } }
    return ""
}
function Bye($code) { if (-not $Yes) { Write-Host ""; Read-Host (T "press_enter") | Out-Null }; exit $code }

# the language of the install; when it is not known, the computer's own
$old = OldEnv "DEN_LANGUAGE"
if ($old) { Speak $old } else { Speak $Culture }

$Folder = OldEnv "DEN_FOLDER"
if (-not $Folder) { $Folder = Join-Path $env:USERPROFILE "DENMATES" }
$Folder = $Folder -replace "/", "\"

if (-not $Yes) {
    $a = Read-Host ((T "ask_remove") + " [n]")
    if (-not (IsYes $a)) { Write-Host (T "nothing_removed"); Bye 0 }
    if (-not $All) {
        $a = Read-Host ((T "ask_keys") + " [n]")
        if (IsYes $a) { $All = $true }
    }
}

$docker = [bool](Get-Command docker -ErrorAction SilentlyContinue)
$volume = $false
if ($docker) {
    if (-not (DockerOk)) {
        # "is starting" is said only when Docker Desktop's program was found and started
        $dd = Join-Path $env:ProgramFiles "Docker\Docker\Docker Desktop.exe"
        if (-not (Test-Path -LiteralPath $dd)) { $dd = Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop\Docker Desktop.exe" }
        $tried = Test-Path -LiteralPath $dd
        if ($tried) {
            Write-Host (T "un_docker_starting")
            Start-Process $dd
            for ($i = 0; $i -lt 90 -and -not (DockerOk); $i++) { Start-Sleep -Seconds 2 }
        }
        if (-not (DockerOk)) {
            if ($tried) { Write-Host (T "un_docker_not_started") } else { Write-Host (T "un_docker_not_running") }
            Write-Host (T "docker_open_again")
            Bye 1
        }
    }
    if (Test-Path (Join-Path $AppDir "compose.yml")) {
        Push-Location $AppDir
        cmd /c "docker compose -p den-box down >nul 2>&1"
        Pop-Location
    }
    cmd /c "docker rm -f den-box >nul 2>&1"
    # The box is still in Docker: it is said, and nothing more is removed, so that this file can be started again.
    cmd /c "docker container inspect den-box >nul 2>&1"
    if ($LASTEXITCODE -eq 0) {
        Write-Host (T "box_not_removed")
        Write-Host (T "docker_open_again")
        Bye 1
    }
    # Every image of the box goes: this version's, older versions', and den-box:dev, which an installer before
    # 0.2.0 built on this computer. The name of this version's image stands in the file IMAGE.
    $repos = @("den-box")
    $names = Join-Path $AppDir "IMAGE"
    if (Test-Path $names) {
        foreach ($l in [IO.File]::ReadAllLines($names)) {
            if ($l.StartsWith("DEN_IMAGE=")) {
                $repo = $l.Substring(10).Trim()
                $cut = $repo.LastIndexOf(":")
                if ($cut -gt 0) { $repo = $repo.Substring(0, $cut) }
                if ($repo -and ($repos -notcontains $repo)) { $repos += $repo }
            }
        }
    }
    foreach ($repo in $repos) {
        foreach ($i in @(docker image ls --format '{{.Repository}}:{{.Tag}}' $repo 2>$null)) {
            if ($i -and ($i -notmatch "<none>")) { docker image rm $i 2>&1 | Out-Null }
        }
    }
    if ($All) { cmd /c "docker volume rm den-box-home >nul 2>&1" }
    cmd /c "docker volume inspect den-box-home >nul 2>&1"
    $volume = ($LASTEXITCODE -eq 0)
} else {
    Write-Host (T "docker_absent")
}

$lnk = Join-Path ([Environment]::GetFolderPath("Desktop")) "Denmates.lnk"
if (Test-Path $lnk) { Remove-Item -Force $lnk -ErrorAction SilentlyContinue }

$later = $false
if (Test-Path $AppDir) {
    if ($Here.TrimEnd("\") -ieq $AppDir.TrimEnd("\")) {
        # this script and its .bat lie in the program folder: it is removed a moment after this window closes
        $later = $true
    } else {
        Remove-Item -Recurse -Force $AppDir -ErrorAction SilentlyContinue
        if (Test-Path $AppDir) { Write-Host (T "folder_not_removed" @{dir = $AppDir}) }
    }
}

Write-Host ""
Write-Host (T "removed")
Write-Host (T "still_here")
Write-Host ("  - " + (T "left_mates" @{folder = $Folder}))
if ($volume) {
    # asked to go, they are not "kept": they could not be deleted
    if ($All) { Write-Host ("  - " + (T "left_keys_failed")) } else { Write-Host ("  - " + (T "left_keys")) }
}
if ($docker) { Write-Host ("  - " + (T "left_docker")) }
if (-not $later) { Write-Host ("  - " + (T "left_folder")) }
Write-Host (T "tailscale_note")
if (-not $Yes) { Write-Host ""; Read-Host (T "press_enter") | Out-Null }
if ($later) {
    Start-Process cmd.exe -WindowStyle Hidden -WorkingDirectory $env:TEMP -ArgumentList "/c ping -n 4 127.0.0.1 >nul & rmdir /s /q `"$AppDir`""
}
exit 0
