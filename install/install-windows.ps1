# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Denmates installer for Windows. Started by install-windows.bat (double click).
#   Options: -Language NAME  -Folder PATH  -Port N  -Yes (ask nothing: what is there stays)  -New (start anew)  -NoOpen
# It checks Docker Desktop, asks your language, takes the image of Denmates, puts Denmates in %LOCALAPPDATA%\DEN,
# starts it and adds a Denmates shortcut to the desktop. When Docker Desktop is missing it asks, and on a yes it
# fetches Docker's installer from Docker, starts it (Windows asks for permission), opens Docker Desktop and
# waits until Docker answers. The image is the box itself, built once and shipped:
# nothing is built on this computer. It is taken from Docker when it is there already, else from its file in
# the unpacked folder or in one of the two folders above, else by its name; which image, the file IMAGE says.
# Your Mates and their files live in the folder DENMATES in your user folder. To update Denmates, run the
# installer of a newer version: it asks whether to keep what is there or to start anew. Your files are never
# deleted. When you keep it and the new version does not start, the version before runs again.
# It speaks German, French, Italian, English or Spanish: the computer's language at first, then the chosen one
# (-Language, an earlier install, the answer to its question). For any other language it speaks English.
# What it says stands in texts-windows.txt beside this file, which is read as UTF-8 by name.
# This file itself is plain ASCII on purpose: Windows PowerShell 5 reads a script without a byte order mark in
# the computer's own code page, and other letters in it would come out wrong.
param([string]$Language = "", [string]$Folder = "", [int]$Port = 0, [switch]$Yes, [switch]$New, [switch]$NoOpen)

$Here   = Split-Path -Parent $PSScriptRoot
$AppDir = Join-Path $env:LOCALAPPDATA "DEN"
$Utf8   = New-Object System.Text.UTF8Encoding $false
# true when a language, a folder or a port is given: such a run is never "the same version again"
$Asked  = ($Language -ne "") -or ($Folder -ne "") -or ($Port -ne 0)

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
# the two names with a special letter, put together here because this file is plain ASCII
$Fr = "Fran" + [char]0xE7 + "ais"; $Es = "Espa" + [char]0xF1 + "ol"
function LangName($name) {
    # the name the page knows for one of the five languages; any other name stays as it was given
    $c = LangCode $name
    if ($c -eq "de") { return "Deutsch" }
    if ($c -eq "en") { return "English" }
    if ($c -eq "fr") { return $Fr }
    if ($c -eq "it") { return "Italiano" }
    if ($c -eq "es") { return $Es }
    return $name
}
function IsYes($a) { return ("$a".Trim() -match "^[yjos]") }   # yes, ja, oui, si (Spanish and Italian)
$Culture  = (Get-Culture).Name   # the computer's language, as in de-DE
$TextFile = Join-Path $PSScriptRoot "texts-windows.txt"
if (-not (Test-Path -LiteralPath $TextFile)) {
    # the one sentence that cannot come from that file: without special letters, as in install-windows.bat
    $missing = @{
        en = "A file of Denmates is missing: install\texts-windows.txt. Unpack the zip file again. Then start install-windows.bat in the new folder."
        de = "Eine Datei von Denmates fehlt: install\texts-windows.txt. Entpacke die Zip-Datei noch einmal. Starte dann install-windows.bat im neuen Ordner."
        fr = "Il manque un fichier de Denmates : install\texts-windows.txt. Extrayez de nouveau le fichier zip. Lancez ensuite install-windows.bat dans le nouveau dossier."
        it = "Manca un file di Denmates: install\texts-windows.txt. Estrai di nuovo il file zip. Poi avvia install-windows.bat nella nuova cartella."
        es = "Falta un archivo de Denmates: install\texts-windows.txt. Descomprime otra vez el archivo zip. Luego inicia install-windows.bat en la carpeta nueva."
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

function Say($t) { Write-Host ""; Write-Host "== $t" -ForegroundColor Cyan }
function DockerOk { cmd /c "docker info >nul 2>&1"; return ($LASTEXITCODE -eq 0) }
function WaitsDocker($seconds) {
    # true as soon as Docker answers; false when it has not answered after that many seconds by the clock
    $until = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $until) {
        if (DockerOk) { return $true }
        Start-Sleep -Seconds 2
    }
    return $false
}
function DockerPlaces {
    # the two folders Docker Desktop installs itself to: the one for all users, and the one for one user
    return @((Join-Path $env:ProgramFiles "Docker\Docker"), (Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop"))
}
function DockerDesktop {
    # Docker Desktop's program, in the first of the two places that has it; empty when neither has it
    foreach ($d in (DockerPlaces)) {
        $f = Join-Path $d "Docker Desktop.exe"
        if (Test-Path -LiteralPath $f -PathType Leaf) { return $f }
    }
    return ""
}
function DockerPath {
    # Docker's own folders, added to the PATH of this run. A window reads its PATH when it opens: it does not
    # know the docker command of a Docker Desktop that was installed after that.
    foreach ($d in (DockerPlaces)) {
        $bin = Join-Path $d "resources\bin"
        if ((Test-Path -LiteralPath $bin) -and (($env:Path -split ";") -notcontains $bin)) { $env:Path = $env:Path + ";" + $bin }
    }
}
$DockerNew = $false   # true when this run installed Docker Desktop
function GetDocker {
    # Docker Desktop, when it is missing: fetched from Docker's own server and installed by Docker's own installer,
    # on the person's yes. Nothing of it lies in the archive of Denmates. Docker's terms are not accepted here: the
    # person accepts them in Docker Desktop's own window, at its first start.
    # It sets $DockerNew when Docker's installer ended well, and removes the fetched file however it ended.
    # It gives nothing back and is called on a line of its own: were its result taken into a variable, PowerShell
    # would take what curl writes too, and curl's progress would not show.
    $arch = $env:PROCESSOR_ARCHITEW6432   # the computer's own kind, also when this PowerShell is a 32-bit one
    if (-not $arch) { $arch = $env:PROCESSOR_ARCHITECTURE }
    $url = "https://desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe"
    if ($arch -eq "ARM64") { $url = "https://desktop.docker.com/win/main/arm64/Docker%20Desktop%20Installer.exe" }
    $dir = Join-Path $env:TEMP "denmates-docker"
    $exe = Join-Path $dir "Docker Desktop Installer.exe"
    try {
        if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction Stop }
        New-Item -ItemType Directory -Force -Path $dir -ErrorAction Stop | Out-Null
        Write-Host (T "docker_fetching")
        $got = $false
        if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
            # curl shows how far it is
            curl.exe -fL --progress-bar -o $exe $url
            $got = ($LASTEXITCODE -eq 0)
        } else {
            # Windows PowerShell 5 does not offer TLS 1.2 by itself, and its own progress display makes a fetch slow
            [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
            $ProgressPreference = 'SilentlyContinue'
            Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $exe -ErrorAction Stop
            $got = $true
        }
        if ($got -and (Test-Path -LiteralPath $exe -PathType Leaf)) {
            # Windows is asked whether the file is Docker's: its signature must be valid, and the signer's name
            # (CN) must be Docker Inc
            $sig = Get-AuthenticodeSignature -LiteralPath $exe -ErrorAction Stop
            if (($sig.Status -eq "Valid") -and ("$($sig.SignerCertificate.Subject)" -match 'CN="?Docker Inc\.?"?(,|$)')) {
                Write-Host (T "docker_installer_starts")
                Write-Host (T "docker_installer_follow")
                # Docker's own installer, with the one word "install": an install for all users, which needs the
                # right to change the computer (Docker's page: run it as administrator). So it is started with
                # that right (RunAs), and Windows asks the person. A no there ends in the catch below. It ended
                # well when Docker Desktop's program is there afterwards. The number it ends with is not asked:
                # an installer that wants a restart may end with another number than 0, and a start with the
                # administrator's right does not always hand its number back.
                $p = Start-Process -FilePath $exe -ArgumentList "install" -Verb RunAs -Wait -PassThru -ErrorAction Stop
                if (DockerDesktop) { $script:DockerNew = $true }
            }
        }
    } catch {
        $script:DockerNew = $false
    } finally {
        if (Test-Path -LiteralPath $dir) { Remove-Item -LiteralPath $dir -Recurse -Force -ErrorAction SilentlyContinue }
    }
}
function WslOk {
    # Docker Desktop runs in WSL, a part of Windows from Microsoft, and wants version 2.1.5 or later. WSL's own
    # installer writes its version into the registry. wsl.exe is not asked: where WSL is missing, Windows has a
    # stand-in under that name that may put a question of its own. When WSL lies in its folder and names no
    # version, it counts as good: Docker Desktop says what it misses
    $v = ""
    try {
        $k = [Microsoft.Win32.RegistryKey]::OpenBaseKey("LocalMachine", "Registry64").OpenSubKey("SOFTWARE\Microsoft\Windows\CurrentVersion\Lxss\MSI")
        if ($k) { $v = "$($k.GetValue('Version'))".Trim() }
    } catch { $v = "" }
    if ($v -match '^[0-9]+([.][0-9]+){1,3}$') { return ([version]$v -ge [version]"2.1.5") }
    $programs = $env:ProgramW6432   # the 64-bit folder, also when this PowerShell is a 32-bit one
    if (-not $programs) { $programs = $env:ProgramFiles }
    return (Test-Path -LiteralPath (Join-Path $programs "WSL\wsl.exe") -PathType Leaf)
}
function GetWsl {
    # WSL, when it is missing or too old: on the person's yes, by Microsoft's own command, without a Linux of its
    # own (--no-distribution: Docker needs none). An old one that came with Windows does not know that command
    # and is brought up to date (--update). It needs the right to change the computer, so Windows asks the person.
    # The parts of Windows it switches on work only after a restart, so this run ends here and the next one goes
    # on. After a no this run goes on without it, and Docker's own installer says what it misses.
    if (WslOk) { return }
    Write-Host (T "wsl_missing")
    if ($Yes) { $answer = "y" } else { $answer = Read-Host (T "wsl_ask") }
    if (-not (IsYes $answer)) { return }
    Write-Host (T "wsl_starts")
    # after a fault the window stays open until a key is pressed, so that its last line can be read
    $line = "wsl --install --no-distribution || wsl --update || (pause & exit 1)"
    $done = $false
    try {
        $w = Start-Process -FilePath (Join-Path $env:SystemRoot "System32\cmd.exe") -ArgumentList "/c", $line -Verb RunAs -Wait -PassThru -ErrorAction Stop
        # a start with the administrator's right does not always hand its number back: only a number that
        # names a fault is one
        $done = (($null -eq $w.ExitCode) -or ($w.ExitCode -eq 0))
    } catch { $done = $false }
    if ($done) {
        Write-Host (T "wsl_restart")
        exit 0
    }
    Write-Host (T "wsl_failed")
    Write-Host "    wsl --install --no-distribution"
    Write-Host (T "wsl_failed_then")
    exit 1
}
function OldEnv($name) {
    $f = Join-Path $AppDir ".env"
    if (Test-Path $f) { foreach ($l in [IO.File]::ReadAllLines($f)) { if ($l.StartsWith("$name=")) { return $l.Substring($name.Length + 1) } } }
    return ""
}
function Zone {
    # this computer's time zone under its worldwide name (Europe/Berlin); empty when Windows does not tell it
    $z = ""
    try {
        $null = [Windows.Globalization.Calendar,Windows.Globalization,ContentType=WindowsRuntime]
        $z = (New-Object Windows.Globalization.Calendar).GetTimeZone()
    } catch { $z = "" }
    if (-not $z) {
        try { $o = ""; if ([TimeZoneInfo]::TryConvertWindowsIdToIanaId([TimeZoneInfo]::Local.Id, [ref]$o)) { $z = $o } } catch { $z = "" }
    }
    if ("$z" -notmatch '^[A-Za-z0-9_+-]+(/[A-Za-z0-9_+-]+)*$') { $z = "" }
    return "$z"
}
function InImage($name) {
    # a value from the file IMAGE beside the installers (lines NAME=value); empty when the name is not there
    foreach ($l in [IO.File]::ReadAllLines((Join-Path $Here "IMAGE"))) {
        if ($l.StartsWith("$name=")) { return $l.Substring($name.Length + 1).Trim() }
    }
    return ""
}
function PageAnswers($p) {
    # does the box's page answer on that port, over HTTP? An open port alone says nothing: Docker opens it before
    # the box listens. Any answer counts: with a password set the page says 401, which PowerShell reports as an
    # error that carries the answer
    try {
        Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:$p/" -TimeoutSec 5 | Out-Null
        return $true
    } catch {
        return ($null -ne $_.Exception.Response)
    }
}
function Waits($p, $seconds) {
    # true as soon as the page answers on that port; false when it has not answered after that many seconds
    $until = (Get-Date).AddSeconds($seconds)
    while ((Get-Date) -lt $until) {
        if (PageAnswers $p) { return $true }
        Start-Sleep -Seconds 1
    }
    return $false
}
function Kind {
    # this computer's kind: amd64 (Intel and AMD) or arm64 (ARM). Docker is asked, because Docker runs the box;
    # when it does not say, Windows is asked
    $a = docker info --format '{{.Architecture}}' 2>$null
    $a = "$a".Trim()
    if (($a -eq "x86_64") -or ($a -eq "amd64")) { return "amd64" }
    if (($a -eq "aarch64") -or ($a -eq "arm64")) { return "arm64" }
    if (($env:PROCESSOR_ARCHITEW6432 -eq "ARM64") -or ($env:PROCESSOR_ARCHITECTURE -eq "ARM64")) { return "arm64" }
    return "amd64"
}
function ImageHave {
    # the id of the image that Docker holds under this version's name; empty when it holds none
    $have = docker image inspect --format '{{.Id}}' $Image 2>$null
    $have = "$have".Trim()
    if (-not $have) {
        # asked a second way: should a Docker not describe an image made for another kind of computer, it still lists it
        $have = @(docker image ls --no-trunc --format '{{.ID}}' $Image 2>$null) | Select-Object -First 1
        $have = "$have".Trim()
    }
    return $have
}
function ImageFits {
    # is this version's image in Docker? Under its name, with the id that the file IMAGE names
    $have = ImageHave
    if (-not $have) { return $false }
    return (($have -eq $ImageDigest) -or ($have -eq $ImageId))
}
function BoxImages {
    # every image of the box that Docker holds, one name each: this version's, older versions', and den-box:dev,
    # which an installer before 0.2.0 built on this computer
    $repo = $Image
    $cut = $Image.LastIndexOf(":")
    if ($cut -gt 0) { $repo = $Image.Substring(0, $cut) }
    $all = @(docker image ls --format '{{.Repository}}:{{.Tag}}' den-box 2>$null)
    if ($repo -ne "den-box") { $all += @(docker image ls --format '{{.Repository}}:{{.Tag}}' $repo 2>$null) }
    return @($all | Where-Object { $_ -and ($_ -notmatch "<none>") } | Sort-Object -Unique)
}

# the language to speak: the one given, else the one of an earlier install, else the computer's own
Speak $Culture
if ($Language) { Speak $Language } else { $old = OldEnv "DEN_LANGUAGE"; if ($old) { Speak $old } }

# The whole unpacked folder must be here (a start from inside the zip file brings only a part). These files lie
# beside install-windows.bat in the archive, and all of them go into the program folder, with the folder
# "install". The box itself is not among them: it is the image, which Docker keeps.
$Ours = "compose.yml", "VERSION", "IMAGE", "README.txt", "LICENSE", "THIRD_PARTY.md", "install-windows.bat", "uninstall-windows.bat"
foreach ($f in ($Ours + "install\uninstall-windows.ps1")) {
    if (-not (Test-Path -LiteralPath (Join-Path $Here $f))) {
        Write-Host (T "folder_incomplete" @{name = $f})
        Write-Host (T "unpack_again")
        exit 1
    }
}
$Version = ([IO.File]::ReadAllText((Join-Path $Here "VERSION"))).Trim()
$Image   = InImage "DEN_IMAGE"   # the image's name with its version, as in den-box:0.2.0
if ((-not $Version) -or (-not $Image)) {
    Write-Host (T "folder_incomplete" @{name = "IMAGE"})
    Write-Host (T "unpack_again")
    exit 1
}
$Same = ($Here.TrimEnd("\") -ieq $AppDir.TrimEnd("\"))   # started from the program folder itself

Say (T "step_docker")
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { DockerPath }
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Host (T "docker_missing")
    Write-Host (T "docker_terms")
    Write-Host (T "docker_free")
    Write-Host (T "docker_paid")
    if ($Yes) { $answer = "y" } else { $answer = Read-Host (T "docker_install_ask") }
    if (IsYes $answer) {
        GetWsl
        GetDocker
        if (-not $DockerNew) { Write-Host (T "docker_auto_failed") }
    }
    if (-not $DockerNew) {
        # a no, or a step that failed: Docker's page, and the person installs it
        Start-Process "https://www.docker.com/products/docker-desktop/"
        Write-Host (T "docker_from_page")
        Write-Host (T "docker_no_account")
        Write-Host (T "again")
        exit 0
    }
    DockerPath
}
# Docker Desktop's own windows may ask the person to sign in or to make an account at Docker. Denmates needs
# none. So wherever this run starts Docker Desktop or tells the person to open it, it says so
# (docker_no_account), once in a run: not again where the wait that follows ends without Docker.
if (-not (DockerOk)) {
    $dd = DockerDesktop
    if (-not $dd) {
        # Docker Desktop's program is not where it is looked for: nothing was started, so nothing "is starting"
        Write-Host (T "docker_not_running")
        Write-Host (T "docker_no_account")
        Write-Host (T "again")
        exit 1
    }
    if ($DockerNew) { Write-Host (T "docker_opens") } else { Write-Host (T "docker_starting") }
    Write-Host (T "docker_no_account")
    Start-Process $dd
    if ($DockerNew) {
        # At its first start Docker Desktop shows Docker's terms, and Docker answers only after the person has
        # accepted them: ten minutes at most. Then this run goes on with its next step.
        if (-not (WaitsDocker 600)) {
            Write-Host (T "docker_not_ready")
            Write-Host (T "again")
            exit 1
        }
    } else {
        for ($i = 0; $i -lt 90 -and -not (DockerOk); $i++) { Start-Sleep -Seconds 2 }
        if (-not (DockerOk)) {
            Write-Host (T "docker_not_started")
            Write-Host (T "again")
            exit 1
        }
    }
}
Write-Host (T "docker_ready")

# Mates of an earlier install are here: keep them, or start anew? With -Yes they stay (-New starts anew).
# Nothing is changed yet; that comes when the image is there.
$Anew = [bool]$New
$have = $Folder
if (-not $have) { $have = OldEnv "DEN_FOLDER" }
if (-not $have) { $have = Join-Path $env:USERPROFILE "DENMATES" }
if ((-not $Anew) -and (-not $Yes) -and (@(Get-ChildItem -LiteralPath $have -Force -ErrorAction SilentlyContinue).Count -gt 0)) {
    Write-Host ""
    Write-Host (T "there_already" @{folder = $have})
    Write-Host (T "choice_keep")
    Write-Host (T "choice_new")
    $a = Read-Host ((T "choice_ask") + " [1]")
    if ("$a".Trim() -eq "2") { $Anew = $true }
}

Say (T "step_language")
$oldLanguage = OldEnv "DEN_LANGUAGE"
if ((-not $Language) -and (-not $Anew)) { $Language = $oldLanguage }
if (-not $Language) {
    $map = @{ de = "Deutsch"; fr = $Fr; es = $Es; it = "Italiano"; nl = "Nederlands"; en = "English" }
    $d = $map[(Get-Culture).TwoLetterISOLanguageName]; if (-not $d) { $d = "English" }
    if ($oldLanguage) { $d = $oldLanguage }   # who starts anew is asked again, and Enter keeps the language
    if ($Yes) { $Language = $d } else {
        $a = Read-Host ((T "language_ask") + " (Deutsch, $Fr, Italiano, English, $Es, ...) [$d]")
        if ($a) { $Language = $a } else { $Language = $d }
    }
}
$Language = LangName $Language   # "de" or "German" becomes Deutsch: the page knows the five by these names
Speak $Language                  # from here on in the chosen language
Write-Host (T "language_is" @{language = $Language})

# ---- the image: the box, built once and shipped. Nothing is built on this computer.
Say (T "step_image")
# An update: another version is installed here. The person reads first, and again at the end, that what is theirs stays.
$installed = ""
$vf = Join-Path $AppDir "VERSION"
if (Test-Path $vf) { $installed = ([IO.File]::ReadAllText($vf)).Trim() }
$Update = ((-not $Anew) -and (Test-Path (Join-Path $AppDir ".env")) -and ($installed -ne $Version))
if ($Anew) { Write-Host (T "starts_anew") }
if ($Update) { Write-Host (T "update_keeps") }
# Which image: the one for this computer's kind. An ARM computer takes the image for Intel and AMD when this
# version has no other; Docker then runs it through its translation ($Platform goes into .env for compose.yml).
# The installer says nothing about it.
$Kind = Kind
$Key = "AMD64"
if ($Kind -eq "arm64") { $Key = "ARM64" }
$Platform = ""
$File = InImage "DEN_IMAGE_${Key}_FILE"
if ((-not $File) -and ($Kind -eq "arm64")) {
    $Key = "AMD64"
    $File = InImage "DEN_IMAGE_AMD64_FILE"
    if ($File) { $Platform = "linux/amd64" }
}
if (-not $File) {
    Write-Host (T "not_for_chip" @{chip = $Kind})
    exit 1
}
$Sha         = InImage "DEN_IMAGE_${Key}_SHA256"
$ImageDigest = InImage "DEN_IMAGE_${Key}_DIGEST"   # the image's id in a Docker that keeps its images with containerd
$ImageId     = InImage "DEN_IMAGE_${Key}_ID"       # and in a Docker that keeps them the older way
# Where it comes from, in this order: it is in Docker already; its file lies in this folder, or in one of the
# two folders above it (where a second download lies: "Extract All" puts the folder "den" two folders below
# the zip file); it is fetched by its name. Until one of these has worked, nothing on this computer is changed.
$Took = $false   # true when this run brought the image into Docker
if (ImageFits) {
    Write-Host (T "image_there" @{version = $Version})
} else {
    $places = @($Here)
    $above = Split-Path -Parent $Here
    if ($above) {
        $places += $above
        $above = Split-Path -Parent $above
        if ($above) { $places += $above }
    }
    $Found = ""
    foreach ($d in $places) {
        $f = Join-Path $d $File
        if ((-not $Found) -and (Test-Path -LiteralPath $f -PathType Leaf)) { $Found = $f }
    }
    if ($Found) {
        Write-Host (T "image_loading" @{file = $File})
        $sum = ""
        try { $sum = (Get-FileHash -LiteralPath $Found -Algorithm SHA256 -ErrorAction Stop).Hash } catch { $sum = "" }
        if ("$sum".ToLower() -ne $Sha.ToLower()) {
            Write-Host (T "image_damaged" @{file = $Found})
            exit 1
        }
        $Said = @(docker load -i $Found 2>&1 | ForEach-Object { "$_" })
        $code = $LASTEXITCODE
        # The file is the one IMAGE names (its checksum) and Docker has loaded it: an image under this version's
        # name is enough. Its id is not compared here, because another Docker may know the same image by another id.
        $held = ImageHave
        $ok = ($code -eq 0) -and [bool]$held
    } else {
        Write-Host (T "image_fetching")
        if ($Platform) {
            $Said = @(docker pull --platform $Platform $Image 2>&1 | ForEach-Object { "$_" })
        } else {
            $Said = @(docker pull $Image 2>&1 | ForEach-Object { "$_" })
        }
        $code = $LASTEXITCODE
        # what came by the name must be this version's image: here its id is compared
        $ok = ($code -eq 0) -and (ImageFits)
    }
    if (-not $ok) {
        # Docker's own words for a full disk, the same in every language
        if (($Said -join " ") -match "o space left on device") {
            Write-Host (T "disk_full")
            Write-Host (T "again")
            exit 1
        }
        if ($Found) {
            foreach ($l in $Said) { Write-Host $l }
            Write-Host (T "image_not_loaded")
        } else {
            Write-Host (T "image_missing" @{file = $File; folder = $Here})
            Write-Host (T "again")
        }
        exit 1
    }
    $Took = $true
}

# The same version again: when its box runs from this image, its page answers and its shortcut is there, nothing
# is changed. Without the shortcut the run goes on as an install: a run that ended before its last step never
# made it.
$LinkFile = ""
$desk = [Environment]::GetFolderPath("Desktop")
if ($desk) { $LinkFile = Join-Path $desk "Denmates.lnk" }
if ((-not $Took) -and (-not $Asked) -and (-not $Anew) -and ($installed -eq $Version) -and (Test-Path (Join-Path $AppDir "compose.yml")) -and $LinkFile -and (Test-Path -LiteralPath $LinkFile)) {
    $oldPort = OldEnv "DEN_PORT"
    $running = docker inspect --format '{{.State.Running}}' den-box 2>$null
    $boxImage = docker inspect --format '{{.Config.Image}}' den-box 2>$null
    if ($oldPort -and ("$running".Trim() -eq "true") -and ("$boxImage".Trim() -eq $Image) -and (PageAnswers $oldPort)) {
        Write-Host (T "up_to_date" @{version = $Version; url = "http://localhost:$oldPort"})
        if (-not $NoOpen) { Start-Process "http://localhost:$oldPort" }
        exit 0
    }
}

Say (T "step_place")
if (-not $Folder) { $Folder = OldEnv "DEN_FOLDER" }
if (-not $Folder) { $Folder = Join-Path $env:USERPROFILE "DENMATES" }
if ($Port -eq 0) { $p = OldEnv "DEN_PORT"; if ($p) { $Port = [int]$p } }
if ($Port -eq 0) {
    $Port = 7300
    while ((Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue) -and $Port -lt 7400) { $Port++ }
}
$Aside = ""
if ($Anew) {
    # Start anew: the Mates' folder is put aside under a name with today's date, and what the box keeps for itself
    # (sign-ins, keys, settings, its place in Tailscale) goes with its volume. The folder comes first: when it cannot
    # be renamed, the box is started again and everything is as it was. Nothing in the folder is deleted.
    cmd /c "docker stop den-box >nul 2>&1"
    if (@(Get-ChildItem -LiteralPath $Folder -Force -ErrorAction SilentlyContinue).Count -gt 0) {
        $whole  = $Folder.TrimEnd([char[]]"\/")
        $parent = Split-Path -Parent $whole
        $name   = (Split-Path -Leaf $whole) + "-" + (Get-Date -Format "yyyy-MM-dd")
        $free   = $name
        $i = 2
        while (Test-Path -LiteralPath (Join-Path $parent $free)) { $free = "$name-$i"; $i++ }
        try {
            Rename-Item -LiteralPath $whole -NewName $free -ErrorAction Stop
            $Aside = Join-Path $parent $free
        } catch {
            cmd /c "docker start den-box >nul 2>&1"
            Write-Host (T "not_aside" @{folder = $Folder})
            Write-Host (T "again")
            exit 1
        }
    }
    cmd /c "docker rm -f den-box >nul 2>&1"
    cmd /c "docker volume rm den-box-home >nul 2>&1"
    cmd /c "docker volume inspect den-box-home >nul 2>&1"
    if ($LASTEXITCODE -eq 0) { Write-Host (T "signins_stay") }
}
New-Item -ItemType Directory -Force -Path $Folder, $AppDir | Out-Null
# A program folder from before 0.2.0 holds a folder "image", from which that installer built the box. Windows
# does not tell capitals apart: that folder and the file IMAGE are one name. So the folder goes before anything
# is kept or copied. The version before does not need it to start again.
if (-not $Same) {
    $built = Join-Path $AppDir "image"
    if (Test-Path -LiteralPath $built -PathType Container) { Remove-Item -LiteralPath $built -Recurse -Force -ErrorAction SilentlyContinue }
}
# An update: a box of another version is installed. What it needs to start again is kept in the folder
# "before" until the new page answers: its files, and the two files that this run writes anew (.env and the
# file that opens the page). The volume and the Mates' folder are not touched by an update.
$Before = ""
$Saved  = $Ours + ".env" + "den-open.ps1"
$was = docker inspect --format '{{.Config.Image}}' den-box 2>$null
$was = "$was".Trim()
if ((-not $Same) -and $was -and ($was -ne $Image) -and (Test-Path (Join-Path $AppDir "compose.yml"))) {
    $Before = Join-Path $AppDir "before"
    if (Test-Path $Before) { Remove-Item -Recurse -Force $Before }
    New-Item -ItemType Directory -Force -Path $Before | Out-Null
    foreach ($f in $Saved) {
        $src = Join-Path $AppDir $f
        if (Test-Path $src) { Copy-Item $src $Before -Force }
    }
    $src = Join-Path $AppDir "install"
    if (Test-Path $src) { Copy-Item -Recurse $src (Join-Path $Before "install") }
}
if (-not $Same) {
    $dst = Join-Path $AppDir "install"
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    Copy-Item -LiteralPath (Join-Path $Here "install") -Destination $dst -Recurse
    foreach ($f in $Ours) { Copy-Item -LiteralPath (Join-Path $Here $f) -Destination $AppDir -Force }
}
$folderForDocker = $Folder -replace "\\", "/"
# the time zone of this computer, so that a day in Denmates turns at your midnight; when it cannot be read,
# the one of an earlier install, else world time (UTC)
$TimeZone = Zone
if (-not $TimeZone) { $TimeZone = OldEnv "DEN_TZ" }
# .env: this installer's own five lines anew, and every other line of an earlier .env as it is (a person's own
# lines, as DEN_HOSTS for the home network). It is written as UTF-8 without a byte order mark ($Utf8): Docker
# Compose reads it, and a mark would spoil the first name in it
$EnvFile  = Join-Path $AppDir ".env"
$EnvOwn   = "DEN_FOLDER", "DEN_PORT", "DEN_LANGUAGE", "DEN_TZ", "DEN_PLATFORM"
$EnvLines = @("DEN_FOLDER=$folderForDocker", "DEN_PORT=$Port", "DEN_LANGUAGE=$Language", "DEN_TZ=$TimeZone", "DEN_PLATFORM=$Platform")
if (Test-Path $EnvFile) {
    foreach ($l in [IO.File]::ReadAllLines($EnvFile, [Text.Encoding]::UTF8)) {
        if ($EnvOwn -notcontains $l.Split("=")[0]) { $EnvLines += $l }
    }
}
[IO.File]::WriteAllText($EnvFile, (($EnvLines -join "`n") + "`n"), $Utf8)
$Url = "http://localhost:$Port"
# The file that the shortcut starts. It is written as it stands here, plain ASCII, and names no folder of this
# computer: Windows PowerShell 5 reads a script without a byte order mark in the computer's own code page, and
# a folder with a letter outside ASCII in its name (a user named with an umlaut) would come out wrong. It finds
# its folder by itself ($PSScriptRoot), and asks Windows for the two folders of Docker Desktop when it runs.
# The one thing put in is the port. It waits for the page as this installer does: until it answers over HTTP,
# 120 seconds at most.
$open = @'
# Start Denmates if it is not running, wait until its page answers, then open the page.
cmd /c "docker info >nul 2>&1"
if ($LASTEXITCODE -ne 0) {
    # Docker Desktop's program, from the first of the two places Docker installs itself to that has it
    foreach ($d in (Join-Path $env:ProgramFiles "Docker\Docker"), (Join-Path $env:LOCALAPPDATA "Programs\DockerDesktop")) {
        $dd = Join-Path $d "Docker Desktop.exe"
        if (Test-Path -LiteralPath $dd) { Start-Process $dd; break }
    }
    for ($i = 0; $i -lt 90; $i++) { Start-Sleep -Seconds 2; cmd /c "docker info >nul 2>&1"; if ($LASTEXITCODE -eq 0) { break } }
}
Set-Location -LiteralPath $PSScriptRoot
cmd /c "docker compose -p den-box up -d >nul 2>&1"
$until = (Get-Date).AddSeconds(120)
while ((Get-Date) -lt $until) {
    try {
        Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:DEN_PORT/" -TimeoutSec 5 | Out-Null
        break
    } catch {
        if ($null -ne $_.Exception.Response) { break }
    }
    Start-Sleep -Seconds 1
}
Start-Process "http://localhost:DEN_PORT"
'@
[IO.File]::WriteAllText((Join-Path $AppDir "den-open.ps1"), $open.Replace("DEN_PORT", "$Port"), [Text.Encoding]::ASCII)
Write-Host (T "program_in" @{dir = $AppDir})
Write-Host (T "mates_in" @{folder = $Folder})
if ($Aside) { Write-Host (T "put_aside" @{folder = $Aside}) }
if ($TimeZone) { Write-Host (T "zone_is" @{zone = $TimeZone}) } else { Write-Host (T "zone_unknown") }

Say (T "step_start" @{version = $Version})
Push-Location $AppDir
docker compose -p den-box up -d
$Started = ($LASTEXITCODE -eq 0)
Pop-Location
$Up = $false
if ($Started) { $Up = Waits $Port 120 }
if ((-not $Up) -and $Before) {
    # The new version did not start. Its last lines are kept in a file, the files of the version before come
    # back, .env among them, and that version is started again.
    $Why = ""
    if ($Started) {
        $Why = Join-Path $AppDir "update-failed.txt"
        $last = @(docker logs --tail 100 den-box 2>&1 | ForEach-Object { "$_" })
        [IO.File]::WriteAllText($Why, (($last -join "`r`n") + "`r`n"), $Utf8)
    }
    foreach ($f in $Saved) {
        $kept = Join-Path $Before $f
        $dst  = Join-Path $AppDir $f
        if (Test-Path $kept) { Copy-Item $kept $dst -Force } elseif (Test-Path $dst) { Remove-Item -Force $dst }
    }
    $dst = Join-Path $AppDir "install"
    if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
    $kept = Join-Path $Before "install"
    if (Test-Path $kept) { Copy-Item -Recurse $kept $dst }
    Remove-Item -Recurse -Force $Before
    # .env is the one of the version before again: that version answers on the port that .env names
    $p = OldEnv "DEN_PORT"
    if ($p) { $Port = [int]$p; $Url = "http://localhost:$Port" }
    Push-Location $AppDir
    cmd /c "docker compose -p den-box up -d --no-build >nul 2>&1"
    Pop-Location
    if (Waits $Port 120) {
        if ($Took) { docker image rm $Image 2>&1 | Out-Null }   # the new image goes, as it came
        Write-Host (T "update_back" @{url = $Url})
        if ($Why) { Write-Host (T "update_why" @{file = $Why}) }
        exit 1
    }
}
if (-not $Up) {
    if ($Started) {
        Write-Host (T "page_silent")
        Write-Host "    docker logs den-box"
    } else {
        Write-Host (T "start_failed")
    }
    exit 1
}

Say (T "step_open")
# The new page answers. Only now what a version before left goes: its files, what an installer before 0.2.0
# copied here to build the box, and every other image of the box. The folder "image" is not in this list: it
# went before the copy, and on Windows its name is the name of the file IMAGE, which stays.
foreach ($d in "before", "server", "template", "beasts", "bin", "design") {
    $gone = Join-Path $AppDir $d
    if (Test-Path $gone) { Remove-Item -Recurse -Force $gone -ErrorAction SilentlyContinue }
}
foreach ($f in "Dockerfile", ".dockerignore", "update-failed.txt") {
    $gone = Join-Path $AppDir $f
    if (Test-Path $gone) { Remove-Item -Force $gone -ErrorAction SilentlyContinue }
}
foreach ($i in (@(BoxImages) + $was)) {   # $was: the image the box ran from before
    if ($i -and ($i -ne $Image)) { docker image rm $i 2>&1 | Out-Null }
}
$made = $false   # true when the shortcut is on the desktop
if ($LinkFile) {
    try {
        $lnk = (New-Object -ComObject WScript.Shell).CreateShortcut($LinkFile)
        $lnk.TargetPath = "powershell.exe"
        $lnk.Arguments = "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$(Join-Path $AppDir 'den-open.ps1')`""
        $lnk.Description = (T "icon_comment")
        $lnk.Save()
        $made = Test-Path -LiteralPath $LinkFile
    } catch { $made = $false }
}
Write-Host ""
Write-Host (T "running" @{url = $Url})
if ($made) { Write-Host (T "shortcut_added") } else { Write-Host (T "shortcut_none" @{url = $Url}) }
if ($Update) { Write-Host (T "update_done" @{version = $Version}) } else { Write-Host (T "first_start") }
Write-Host (T "remove_how" @{dir = $AppDir})
if (-not $NoOpen) { Start-Process $Url }
