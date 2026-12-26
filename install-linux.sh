#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Denmates installer for Linux.
#   Double click this file and choose "Run in terminal", or type:  bash install-linux.sh
#   Options: --language NAME   --folder PATH   --port N   --yes (ask nothing: what is there stays)   --new (start anew)   --no-open (do not open the page)
# It checks Docker, asks your language, takes the image of Denmates, puts Denmates in ~/.local/share/den, starts
# it and adds a Denmates icon. The image is the box itself, built once and shipped: nothing is built on this
# computer. It is taken from Docker when it is there already, else from its file in this folder or in one of
# the two folders above, else by its name; which image, the file IMAGE beside this one says.
# Your Mates and their files live in ~/DENMATES. To update Denmates, run the installer of a newer version:
# it asks whether to keep what is there or to start anew. Your files are never deleted. When you keep it and the
# new version does not start, the version before runs again.
# It speaks German, French, Italian, English or Spanish: the computer's language at first, then the chosen one
# (--language, an earlier install, the answer to its question). For any other language it speaks English.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/den"
OLDENV="$APPDIR/.env"

# ---- what this file says ------------------------------------------------------------------------------------
# Every sentence for the person stands in the table inside t(), one line each: key|language|text, in English,
# German, French, Spanish and Italian. "t KEY" prints the text in the language $L and fills each {gap} it is given.
# The table is read as it is written: a quote, a % or a $ in a text needs no care.
# tests/check_installers.sh looks that no language is missing. The lines of this part outside the table are
# the same in the four shell files and run on bash 3.2 (the one a Mac has).
L=en
lang_code() {   # de, fr, it, en or es for one of the five languages, however it is named or spelled (Deutsch,
  # german, de, de_DE.UTF-8); nothing for any other language. Whole names only: Esperanto is not Spanish.
  shopt -s nocasematch
  case "$1" in
    de|de[-_.@]*|deutsch|german|allemand|alem*n) echo de ;;
    fr|fr[-_.@]*|fran*ais|french|franz*sisch|franc*s) echo fr ;;
    it|it[-_.@]*|italiano|italian|italienisch|italien) echo it ;;
    es|es[-_.@]*|espa*ol|spanish|spanisch|espagnol|castellano) echo es ;;
    en|en[-_.@]*|english|englisch|anglais|ingl*s) echo en ;;
  esac
  shopt -u nocasematch
}
speak() {       # speak NAME: from here on in that language; English when it is none of the five
  L="$(lang_code "$1")"; L="${L:-en}"
}
t() {           # t KEY [GAP VALUE]...
  local key="$1" k l s en="" out="" gap rest
  shift
  while IFS='|' read -r k l s; do
    [ "$k" = "$key" ] || continue
    if [ "$l" = "$L" ]; then out="$s"; break; fi
    if [ "$l" = en ]; then en="$s"; fi
  done <<'DEN_TEXTS'
unknown_option|en|Unknown option: {opt}
unknown_option|de|Unbekannte Option: {opt}
unknown_option|fr|Option inconnue : {opt}
unknown_option|es|Opción desconocida: {opt}
unknown_option|it|Opzione sconosciuta: {opt}

press_enter|en|Press Enter to close.
press_enter|de|Drücke Enter zum Schließen.
press_enter|fr|Appuyez sur Entrée pour fermer.
press_enter|es|Pulsa Intro para cerrar.
press_enter|it|Premi Invio per chiudere.

yes_letter|en|y
yes_letter|de|j
yes_letter|fr|o
yes_letter|es|s
yes_letter|it|s

again|en|Then start this installer again.
again|de|Starte dann die Installation noch einmal.
again|fr|Relancez ensuite l'installation.
again|es|Después, inicia la instalación otra vez.
again|it|Poi avvia di nuovo l'installazione.

folder_incomplete|en|This folder is not complete: {name} is missing.
folder_incomplete|de|Dieser Ordner ist nicht vollständig: {name} fehlt.
folder_incomplete|fr|Ce dossier n'est pas complet : il manque {name}.
folder_incomplete|es|Esta carpeta no está completa: falta {name}.
folder_incomplete|it|Questa cartella non è completa: manca {name}.

unpack_again|en|Unpack the downloaded file again. Then start install-linux.sh in the new folder.
unpack_again|de|Entpacke die heruntergeladene Datei noch einmal. Starte dann install-linux.sh im neuen Ordner.
unpack_again|fr|Décompressez de nouveau le fichier téléchargé. Lancez ensuite install-linux.sh dans le nouveau dossier.
unpack_again|es|Descomprime otra vez el archivo descargado. Después, inicia install-linux.sh en la carpeta nueva.
unpack_again|it|Estrai di nuovo il file scaricato. Poi avvia install-linux.sh nella nuova cartella.

step_docker|en|1/6 Checking Docker
step_docker|de|1/6 Docker prüfen
step_docker|fr|1/6 Vérification de Docker
step_docker|es|1/6 Comprobar Docker
step_docker|it|1/6 Controllo Docker

docker_missing|en|Docker is not installed. Docker is the program in which Denmates runs.
docker_missing|de|Docker ist nicht installiert. Docker ist das Programm, in dem Denmates läuft.
docker_missing|fr|Docker n'est pas installé. Docker est le programme dans lequel Denmates fonctionne.
docker_missing|es|Docker no está instalado. Docker es el programa en el que funciona Denmates.
docker_missing|it|Docker non è installato. Docker è il programma in cui gira Denmates.

docker_install_ask|en|Install Docker now with Docker's own script? It needs your password. (y/n)
docker_install_ask|de|Docker jetzt mit Dockers eigenem Skript installieren? Dafür brauchst du dein Passwort. (j/n)
docker_install_ask|fr|Installer Docker maintenant avec le script de Docker ? Il vous faudra votre mot de passe. (o/n)
docker_install_ask|es|¿Instalar Docker ahora con el script de Docker? Hará falta tu contraseña. (s/n)
docker_install_ask|it|Installare ora Docker con lo script di Docker? Servirà la tua password. (s/n)

docker_relogin|en|Docker is installed. Log out and log in again. After that your user may use Docker. Then start this installer again.
docker_relogin|de|Docker ist installiert. Melde dich ab und wieder an. Danach darf dein Benutzer Docker verwenden. Starte dann die Installation noch einmal.
docker_relogin|fr|Docker est installé. Fermez votre session, puis ouvrez-la de nouveau. Votre utilisateur pourra alors utiliser Docker. Relancez ensuite l'installation.
docker_relogin|es|Docker está instalado. Cierra la sesión y vuelve a entrar. Así tu usuario podrá usar Docker. Después, inicia la instalación otra vez.
docker_relogin|it|Docker è installato. Esci dalla sessione e accedi di nuovo. Dopo, il tuo utente può usare Docker. Poi avvia di nuovo l'installazione.

docker_install_failed|en|Docker could not be installed. This page says how to install it: https://docs.docker.com/engine/install/
docker_install_failed|de|Docker ließ sich nicht installieren. Diese Seite erklärt, wie es geht: https://docs.docker.com/engine/install/
docker_install_failed|fr|Docker n'a pas pu être installé. Cette page explique comment faire : https://docs.docker.com/engine/install/
docker_install_failed|es|No se pudo instalar Docker. Esta página explica cómo hacerlo: https://docs.docker.com/engine/install/
docker_install_failed|it|Non riesco a installare Docker. Questa pagina spiega come fare: https://docs.docker.com/engine/install/

docker_install_first|en|Install Docker first. This page says how: https://docs.docker.com/engine/install/
docker_install_first|de|Installiere zuerst Docker. Diese Seite erklärt, wie es geht: https://docs.docker.com/engine/install/
docker_install_first|fr|Installez d'abord Docker. Cette page explique comment faire : https://docs.docker.com/engine/install/
docker_install_first|es|Instala primero Docker. Esta página explica cómo hacerlo: https://docs.docker.com/engine/install/
docker_install_first|it|Prima installa Docker. Questa pagina spiega come fare: https://docs.docker.com/engine/install/

docker_no_right|en|Docker is installed, but your user may not use it yet. Type this line:
docker_no_right|de|Docker ist installiert, aber dein Benutzer darf es noch nicht verwenden. Gib diese Zeile ein:
docker_no_right|fr|Docker est installé, mais votre utilisateur n'a pas encore le droit de l'utiliser. Saisissez cette ligne :
docker_no_right|es|Docker está instalado, pero tu usuario aún no puede usarlo. Escribe esta línea:
docker_no_right|it|Docker è installato, ma il tuo utente non può ancora usarlo. Scrivi questa riga:

relogin_again|en|Then log out and log in again. After that, start this installer again.
relogin_again|de|Melde dich dann ab und wieder an. Starte danach die Installation noch einmal.
relogin_again|fr|Fermez ensuite votre session, puis ouvrez-la de nouveau. Après cela, relancez l'installation.
relogin_again|es|Luego cierra la sesión y vuelve a entrar. Después, inicia la instalación otra vez.
relogin_again|it|Poi esci dalla sessione e accedi di nuovo. Dopo, avvia di nuovo l'installazione.

docker_not_running|en|Docker is installed but not running. Start it with this line, or open Docker Desktop:
docker_not_running|de|Docker ist installiert, läuft aber nicht. Starte es mit dieser Zeile oder öffne Docker Desktop:
docker_not_running|fr|Docker est installé, mais il n'est pas démarré. Démarrez-le avec cette ligne, ou ouvrez Docker Desktop :
docker_not_running|es|Docker está instalado, pero no está en marcha. Inícialo con esta línea o abre Docker Desktop:
docker_not_running|it|Docker è installato, ma non è in funzione. Avvialo con questa riga o apri Docker Desktop:

docker_no_account|en|If Docker Desktop asks you to sign in or sign up, skip that. Denmates needs no Docker account.
docker_no_account|de|Fragt Docker Desktop nach einer Anmeldung oder einem Konto, überspringe das. Denmates braucht kein Konto bei Docker.
docker_no_account|fr|Si Docker Desktop vous demande de vous connecter ou de créer un compte, passez cette étape. Denmates n'a pas besoin de compte Docker.
docker_no_account|es|Si Docker Desktop te pide iniciar sesión o crear una cuenta, omite ese paso. Denmates no necesita ninguna cuenta de Docker.
docker_no_account|it|Se Docker Desktop ti chiede di accedere o di creare un account, salta quel passo. Denmates non ha bisogno di un account Docker.

compose_apt|en|Docker Compose is missing. It is a part of Docker. Install it with this line:
compose_apt|de|Docker Compose fehlt. Es ist ein Teil von Docker. Installiere es mit dieser Zeile:
compose_apt|fr|Il manque Docker Compose. C'est une partie de Docker. Installez-le avec cette ligne :
compose_apt|es|Falta Docker Compose. Es una parte de Docker. Instálalo con esta línea:
compose_apt|it|Manca Docker Compose. È una parte di Docker. Installalo con questa riga:

compose_page|en|Docker Compose is missing. It is a part of Docker. This page says how to install it: https://docs.docker.com/compose/install/linux/
compose_page|de|Docker Compose fehlt. Es ist ein Teil von Docker. Diese Seite erklärt, wie du es installierst: https://docs.docker.com/compose/install/linux/
compose_page|fr|Il manque Docker Compose. C'est une partie de Docker. Cette page explique comment l'installer : https://docs.docker.com/compose/install/linux/
compose_page|es|Falta Docker Compose. Es una parte de Docker. Esta página explica cómo instalarlo: https://docs.docker.com/compose/install/linux/
compose_page|it|Manca Docker Compose. È una parte di Docker. Questa pagina spiega come installarlo: https://docs.docker.com/compose/install/linux/

docker_ready|en|Docker {version} is ready.
docker_ready|de|Docker {version} ist bereit.
docker_ready|fr|Docker {version} est prêt.
docker_ready|es|Docker {version} está listo.
docker_ready|it|Docker {version} è pronto.

there_already|en|Your Mates are on this computer already: {folder}
there_already|de|Deine Mates sind schon auf diesem Computer: {folder}
there_already|fr|Vos Mates sont déjà sur cet ordinateur : {folder}
there_already|es|Tus Mates ya están en este ordenador: {folder}
there_already|it|I tuoi Mates sono già su questo computer: {folder}

choice_keep|en|1  Keep them. Your Mates and your settings stay.
choice_keep|de|1  Behalten. Deine Mates und deine Einstellungen bleiben.
choice_keep|fr|1  Les garder. Vos Mates et vos réglages restent.
choice_keep|es|1  Conservarlos. Tus Mates y tus ajustes se quedan.
choice_keep|it|1  Tenerli. I tuoi Mates e le tue impostazioni restano.

choice_new|en|2  Start anew. Denmates is then as on its first day. The old folder stays on this computer under another name. You sign in to the AI services and to Tailscale again.
choice_new|de|2  Neu anfangen. Denmates ist dann wie am ersten Tag. Der alte Ordner bleibt unter einem anderen Namen auf diesem Computer. Bei den KI-Diensten und bei Tailscale meldest du dich neu an.
choice_new|fr|2  Recommencer. Denmates est alors comme au premier jour. L'ancien dossier reste sur cet ordinateur sous un autre nom. Vous vous reconnectez aux services d'IA et à Tailscale.
choice_new|es|2  Empezar de nuevo. Denmates queda como el primer día. La carpeta antigua se queda en este ordenador con otro nombre. Vuelves a iniciar sesión en los servicios de IA y en Tailscale.
choice_new|it|2  Ricominciare. Denmates è come il primo giorno. La vecchia cartella resta su questo computer con un altro nome. Accedi di nuovo ai servizi IA e a Tailscale.

choice_ask|en|1 or 2?
choice_ask|de|1 oder 2?
choice_ask|fr|1 ou 2 ?
choice_ask|es|¿1 o 2?
choice_ask|it|1 o 2?

starts_anew|en|Denmates starts anew.
starts_anew|de|Denmates fängt neu an.
starts_anew|fr|Denmates recommence.
starts_anew|es|Denmates empieza de nuevo.
starts_anew|it|Denmates ricomincia.

put_aside|en|The old folder is here now: {folder}
put_aside|de|Der alte Ordner liegt jetzt hier: {folder}
put_aside|fr|L'ancien dossier se trouve maintenant ici : {folder}
put_aside|es|La carpeta antigua está ahora aquí: {folder}
put_aside|it|La vecchia cartella ora è qui: {folder}

not_aside|en|The folder {folder} could not be renamed. So nothing was changed. Close what has it open.
not_aside|de|Der Ordner {folder} ließ sich nicht umbenennen. Darum wurde nichts geändert. Schließe, was ihn offen hat.
not_aside|fr|Le dossier {folder} n'a pas pu être renommé. Rien n'a donc été changé. Fermez ce qui l'utilise.
not_aside|es|No se pudo cambiar el nombre de la carpeta {folder}. Por eso no se ha cambiado nada. Cierra lo que la tenga abierta.
not_aside|it|Non riesco a cambiare nome alla cartella {folder}. Per questo non ho cambiato niente. Chiudi quello che la tiene aperta.

signins_stay|en|The old sign-ins could not be deleted. To delete them, type: docker volume rm den-box-home
signins_stay|de|Die alten Anmeldungen ließen sich nicht löschen. Zum Löschen gib ein: docker volume rm den-box-home
signins_stay|fr|Les anciennes connexions n'ont pas pu être supprimées. Pour les supprimer, saisissez : docker volume rm den-box-home
signins_stay|es|No se pudieron borrar los inicios de sesión antiguos. Para borrarlos, escribe: docker volume rm den-box-home
signins_stay|it|Non riesco a eliminare i vecchi accessi. Per eliminarli, scrivi: docker volume rm den-box-home

step_language|en|2/6 Language
step_language|de|2/6 Sprache
step_language|fr|2/6 Langue
step_language|es|2/6 Idioma
step_language|it|2/6 Lingua

language_ask|en|In which language should Denmates and your Mates work?
language_ask|de|In welcher Sprache sollen Denmates und deine Mates arbeiten?
language_ask|fr|Dans quelle langue Denmates et vos Mates doivent-ils travailler ?
language_ask|es|¿En qué idioma deben trabajar Denmates y tus Mates?
language_ask|it|In quale lingua devono lavorare Denmates e i tuoi Mates?

language_word|en|Language
language_word|de|Sprache
language_word|fr|Langue
language_word|es|Idioma
language_word|it|Lingua

language_is|en|Language: {language}. You can change it on the page.
language_is|de|Sprache: {language}. Du kannst sie auf der Seite ändern.
language_is|fr|Langue : {language}. Vous pouvez la changer sur la page.
language_is|es|Idioma: {language}. Puedes cambiarlo en la página.
language_is|it|Lingua: {language}. Puoi cambiarla nella pagina.

step_image|en|3/6 Getting Denmates
step_image|de|3/6 Denmates holen
step_image|fr|3/6 Récupération de Denmates
step_image|es|3/6 Obtener Denmates
step_image|it|3/6 Prendo Denmates

not_for_chip|en|This version of Denmates has nothing for this computer's chip ({chip}). It cannot be installed here.
not_for_chip|de|Diese Version von Denmates hat nichts für den Chip dieses Computers ({chip}). Sie lässt sich hier nicht installieren.
not_for_chip|fr|Cette version de Denmates n'a rien pour la puce de cet ordinateur ({chip}). Elle ne peut pas être installée ici.
not_for_chip|es|Esta versión de Denmates no tiene nada para el chip de este ordenador ({chip}). No se puede instalar aquí.
not_for_chip|it|Questa versione di Denmates non ha niente per il chip di questo computer ({chip}). Qui non si può installare.

image_there|en|Denmates {version} is already in Docker.
image_there|de|Denmates {version} ist schon in Docker.
image_there|fr|Denmates {version} est déjà dans Docker.
image_there|es|Denmates {version} ya está en Docker.
image_there|it|Denmates {version} è già in Docker.

image_loading|en|Loading Denmates from the file {file}. This can take a few minutes. Please wait ...
image_loading|de|Denmates wird aus der Datei {file} geladen. Das kann ein paar Minuten dauern. Bitte warte ...
image_loading|fr|Chargement de Denmates depuis le fichier {file}. Cela peut prendre quelques minutes. Veuillez patienter ...
image_loading|es|Cargando Denmates desde el archivo {file}. Puede tardar unos minutos. Espera, por favor ...
image_loading|it|Carico Denmates dal file {file}. Può richiedere qualche minuto. Aspetta ...

image_fetching|en|Fetching Denmates from the internet. This can take a few minutes. Please wait ...
image_fetching|de|Denmates wird aus dem Internet geholt. Das kann ein paar Minuten dauern. Bitte warte ...
image_fetching|fr|Téléchargement de Denmates depuis Internet. Cela peut prendre quelques minutes. Veuillez patienter ...
image_fetching|es|Descargando Denmates de internet. Puede tardar unos minutos. Espera, por favor ...
image_fetching|it|Scarico Denmates da internet. Può richiedere qualche minuto. Aspetta ...

image_damaged|en|The file {file} is damaged. Download Denmates again. Then start the installer in the new folder.
image_damaged|de|Die Datei {file} ist beschädigt. Lade Denmates noch einmal herunter. Starte dann die Installation im neuen Ordner.
image_damaged|fr|Le fichier {file} est endommagé. Téléchargez de nouveau Denmates. Lancez ensuite l'installation dans le nouveau dossier.
image_damaged|es|El archivo {file} está dañado. Descarga Denmates otra vez. Después, inicia la instalación en la carpeta nueva.
image_damaged|it|Il file {file} è danneggiato. Scarica di nuovo Denmates. Poi avvia l'installazione nella nuova cartella.

image_missing|en|A file of Denmates is missing: {file}. Put it into this folder: {folder}
image_missing|de|Eine Datei von Denmates fehlt: {file}. Lege sie in diesen Ordner: {folder}
image_missing|fr|Il manque un fichier de Denmates : {file}. Placez-le dans ce dossier : {folder}
image_missing|es|Falta un archivo de Denmates: {file}. Ponlo en esta carpeta: {folder}
image_missing|it|Manca un file di Denmates: {file}. Mettilo in questa cartella: {folder}

image_not_loaded|en|Denmates could not be loaded into Docker. The lines above say why.
image_not_loaded|de|Denmates ließ sich nicht in Docker laden. Die Zeilen darüber sagen, warum.
image_not_loaded|fr|Denmates n'a pas pu être chargé dans Docker. Les lignes ci-dessus disent pourquoi.
image_not_loaded|es|No se pudo cargar Denmates en Docker. Las líneas de arriba dicen por qué.
image_not_loaded|it|Non riesco a caricare Denmates in Docker. Le righe qui sopra dicono perché.

disk_full|en|Docker has no room left on the disk for Denmates. Free some space on this computer.
disk_full|de|Docker hat auf der Festplatte keinen Platz mehr für Denmates. Mach Platz auf diesem Computer.
disk_full|fr|Docker n'a plus de place sur le disque pour Denmates. Libérez de la place sur cet ordinateur.
disk_full|es|Docker ya no tiene sitio en el disco para Denmates. Libera espacio en este ordenador.
disk_full|it|Docker non ha più spazio sul disco per Denmates. Libera un po' di spazio su questo computer.

up_to_date|en|Denmates {version} is up to date and running: {url}
up_to_date|de|Denmates {version} ist aktuell und läuft: {url}
up_to_date|fr|Denmates {version} est à jour et en marche : {url}
up_to_date|es|Denmates {version} está al día y en marcha: {url}
up_to_date|it|Denmates {version} è aggiornato e in funzione: {url}

step_place|en|4/6 Putting Denmates in place
step_place|de|4/6 Denmates einrichten
step_place|fr|4/6 Préparation de Denmates
step_place|es|4/6 Preparar Denmates
step_place|it|4/6 Preparo Denmates

both_folders|en|Both {old} and {new} exist. Nothing is moved. Your Mates stay in {old}.
both_folders|de|Es gibt {old} und {new}. Nichts wird verschoben. Deine Mates bleiben in {old}.
both_folders|fr|{old} et {new} existent tous les deux. Rien n'est déplacé. Vos Mates restent dans {old}.
both_folders|es|Existen {old} y {new}. No se mueve nada. Tus Mates se quedan en {old}.
both_folders|it|Esistono sia {old} sia {new}. Non sposto niente. I tuoi Mates restano in {old}.

folder_renamed|en|Your folder DEN is now called DENMATES. Everything in it is kept.
folder_renamed|de|Dein Ordner DEN heißt jetzt DENMATES. Alles darin bleibt erhalten.
folder_renamed|fr|Votre dossier DEN s'appelle maintenant DENMATES. Tout son contenu est gardé.
folder_renamed|es|Tu carpeta DEN se llama ahora DENMATES. Todo lo que contiene se conserva.
folder_renamed|it|La tua cartella DEN ora si chiama DENMATES. Tutto quello che contiene resta.

folder_not_renamed|en|The folder {old} could not be renamed. Your Mates stay in it.
folder_not_renamed|de|Der Ordner {old} ließ sich nicht umbenennen. Deine Mates bleiben darin.
folder_not_renamed|fr|Le dossier {old} n'a pas pu être renommé. Vos Mates y restent.
folder_not_renamed|es|No se pudo cambiar el nombre de la carpeta {old}. Tus Mates se quedan en ella.
folder_not_renamed|it|Non riesco a cambiare nome alla cartella {old}. I tuoi Mates restano lì.

open_in_browser|en|Open {url} in your browser.
open_in_browser|de|Öffne {url} in deinem Browser.
open_in_browser|fr|Ouvrez {url} dans votre navigateur.
open_in_browser|es|Abre {url} en tu navegador.
open_in_browser|it|Apri {url} nel browser.

program_in|en|Program: {dir}
program_in|de|Programm: {dir}
program_in|fr|Programme : {dir}
program_in|es|Programa: {dir}
program_in|it|Programma: {dir}

mates_in|en|Your Mates and their files: {folder}
mates_in|de|Deine Mates und ihre Dateien: {folder}
mates_in|fr|Vos Mates et leurs fichiers : {folder}
mates_in|es|Tus Mates y sus archivos: {folder}
mates_in|it|I tuoi Mates e i loro file: {folder}

zone_is|en|Time zone: {zone}
zone_is|de|Zeitzone: {zone}
zone_is|fr|Fuseau horaire : {zone}
zone_is|es|Zona horaria: {zone}
zone_is|it|Fuso orario: {zone}

zone_unknown|en|Time zone: UTC. The time zone of this computer could not be read.
zone_unknown|de|Zeitzone: UTC. Die Zeitzone dieses Computers ließ sich nicht lesen.
zone_unknown|fr|Fuseau horaire : UTC. Le fuseau horaire de cet ordinateur n'a pas pu être lu.
zone_unknown|es|Zona horaria: UTC. No se pudo leer la zona horaria de este ordenador.
zone_unknown|it|Fuso orario: UTC. Non riesco a leggere il fuso orario di questo computer.

step_start|en|5/6 Starting Denmates {version}
step_start|de|5/6 Denmates {version} starten
step_start|fr|5/6 Démarrage de Denmates {version}
step_start|es|5/6 Iniciar Denmates {version}
step_start|it|5/6 Avvio Denmates {version}

start_failed|en|Denmates could not be started. The lines above say why.
start_failed|de|Denmates ließ sich nicht starten. Die Zeilen darüber sagen, warum.
start_failed|fr|Denmates n'a pas pu démarrer. Les lignes ci-dessus disent pourquoi.
start_failed|es|No se pudo iniciar Denmates. Las líneas de arriba dicen por qué.
start_failed|it|Non riesco ad avviare Denmates. Le righe qui sopra dicono perché.

update_keeps|en|Denmates is being updated: your Mates and your settings stay.
update_keeps|de|Denmates wird aktualisiert: deine Mates und deine Einstellungen bleiben.
update_keeps|fr|Denmates est mis à jour : vos Mates et vos réglages restent.
update_keeps|es|Denmates se actualiza: tus Mates y tus ajustes se conservan.
update_keeps|it|Aggiorno Denmates: i tuoi Mates e le tue impostazioni restano.

update_done|en|Denmates now has version {version}: your Mates and your settings are still there.
update_done|de|Denmates hat jetzt die Version {version}: deine Mates und deine Einstellungen sind noch da.
update_done|fr|Denmates est maintenant en version {version} : vos Mates et vos réglages sont toujours là.
update_done|es|Denmates ya tiene la versión {version}: tus Mates y tus ajustes siguen ahí.
update_done|it|Ora Denmates ha la versione {version}: i tuoi Mates e le tue impostazioni ci sono ancora.

update_back|en|The new version of Denmates did not start. The version before is running again: {url}
update_back|de|Die neue Version von Denmates ist nicht gestartet. Die Version davor läuft wieder: {url}
update_back|fr|La nouvelle version de Denmates n'a pas démarré. La version précédente est de nouveau en marche : {url}
update_back|es|La nueva versión de Denmates no se ha iniciado. La versión anterior vuelve a estar en marcha: {url}
update_back|it|La nuova versione di Denmates non è partita. È di nuovo in funzione quella di prima: {url}

update_why|en|The reason is written in this file: {file}
update_why|de|Der Grund steht in dieser Datei: {file}
update_why|fr|La raison est écrite dans ce fichier : {file}
update_why|es|El motivo está escrito en este archivo: {file}
update_why|it|Il motivo è scritto in questo file: {file}

step_open|en|6/6 Opening Denmates
step_open|de|6/6 Denmates öffnen
step_open|fr|6/6 Ouverture de Denmates
step_open|es|6/6 Abrir Denmates
step_open|it|6/6 Apro Denmates

page_silent|en|Denmates is started, but its page does not answer yet. Type this line to see why:
page_silent|de|Denmates ist gestartet, aber seine Seite antwortet noch nicht. Gib diese Zeile ein, dann siehst du den Grund:
page_silent|fr|Denmates a démarré, mais sa page ne répond pas encore. Saisissez cette ligne pour voir pourquoi :
page_silent|es|Denmates se ha iniciado, pero su página aún no responde. Escribe esta línea para ver por qué:
page_silent|it|Denmates è avviato, ma la sua pagina non risponde ancora. Scrivi questa riga per vedere perché:

icon_comment|en|Your team of AI helpers
icon_comment|de|Dein Team von KI-Helfern
icon_comment|fr|Votre équipe d'assistants IA
icon_comment|es|Tu equipo de ayudantes de IA
icon_comment|it|La tua squadra di aiutanti IA

running|en|Denmates is running: {url}
running|de|Denmates läuft: {url}
running|fr|Denmates est en marche : {url}
running|es|Denmates está en marcha: {url}
running|it|Denmates è in funzione: {url}

icon_added|en|A Denmates icon is in your applications menu.
icon_added|de|Ein Denmates-Symbol ist in deinem Anwendungsmenü.
icon_added|fr|Une icône Denmates se trouve dans votre menu des applications.
icon_added|es|Hay un icono de Denmates en tu menú de aplicaciones.
icon_added|it|Nel menu delle applicazioni c'è un'icona di Denmates.

first_start|en|On the first start the box installs the AI programs. The page says when they are ready.
first_start|de|Beim ersten Start installiert die Box die KI-Programme. Die Seite sagt, wann sie bereit sind.
first_start|fr|Au premier démarrage, la boîte installe les programmes IA. La page indique quand ils sont prêts.
first_start|es|En el primer inicio, la caja instala los programas de IA. La página avisa cuando están listos.
first_start|it|Al primo avvio la scatola installa i programmi IA. La pagina dice quando sono pronti.

remove_how|en|To remove Denmates, type this line:
remove_how|de|Zum Entfernen von Denmates gib diese Zeile ein:
remove_how|fr|Pour supprimer Denmates, saisissez cette ligne :
remove_how|es|Para quitar Denmates, escribe esta línea:
remove_how|it|Per togliere Denmates, scrivi questa riga:
DEN_TEXTS
  [ -n "$out" ] || out="$en"
  while [ $# -ge 2 ]; do
    gap="{$1}"; rest="$out"; out=""
    while case "$rest" in *"$gap"*) true ;; *) false ;; esac; do
      out="$out${rest%%"$gap"*}$2"; rest="${rest#*"$gap"}"
    done
    out="$out$rest"; shift 2
  done
  printf '%s\n' "$out"
}
# ---- end of what this file says -----------------------------------------------------------------------------

# until a language is chosen: the computer's own
speak "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}"
FOLDER=""; PORT=""; LANGUAGE=""; YES=0; OPEN=1; NEW=0; OLDLANG=""
ASKED=0   # 1 when a language, a folder or a port is given: such a run is never "the same version again"
while [ $# -gt 0 ]; do
  case "$1" in
    --language) LANGUAGE="$2"; ASKED=1; speak "$LANGUAGE"; shift 2 ;;
    --folder)   FOLDER="$2"; ASKED=1; shift 2 ;;
    --port)     PORT="$2"; ASKED=1; shift 2 ;;
    --yes)      YES=1; shift ;;
    --new)      NEW=1; shift ;;
    --no-open)  OPEN=0; shift ;;
    *) t unknown_option opt "$1"; exit 2 ;;
  esac
done
# no language given: the one of an earlier install is spoken from the first line on
if [ -z "$LANGUAGE" ] && [ -f "$OLDENV" ]; then
  OLDLANG="$(sed -n 's/^DEN_LANGUAGE=//p' "$OLDENV")"
  if [ -n "$OLDLANG" ]; then speak "$OLDLANG"; fi
fi
TTY=0; [ -t 0 ] && [ "$YES" = 0 ] && TTY=1

say()  { printf '\n== %s\n' "$*"; }
line() { printf '    %s\n' "$*"; }   # a line to type: the same in every language
ask()  { if [ "$TTY" = 1 ]; then read -r -p "$1 [$2] " REPLY; REPLY="${REPLY:-$2}"; else REPLY="$2"; fi; }
is_yes() { case "$1" in [yYjJoOsS]*) return 0 ;; esac; return 1; }   # yes, ja, oui, sí, sì
lang_name() {   # the name the page knows for one of the five languages; any other name stays as it was given
  case "$(lang_code "$1")" in
    de) echo Deutsch ;; en) echo English ;; fr) echo Français ;; es) echo Español ;; it) echo Italiano ;; *) printf '%s\n' "$1" ;;
  esac
}
bye()  { [ "$TTY" = 1 ] && read -r -p "$(t press_enter)" _; exit "$1"; }
port_open() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
zone() {   # this computer's time zone as a name like Europe/Berlin; nothing when it cannot be read
  local z
  z="$(timedatectl show -p Timezone --value 2>/dev/null)"
  [ -n "$z" ] || z="$(cat /etc/timezone 2>/dev/null)"
  [ -n "$z" ] || z="$(readlink -f /etc/localtime 2>/dev/null | sed -n 's|^.*/zoneinfo/||p')"
  case "$z" in ""|/*|*..*|*[!A-Za-z0-9_+/-]*) return ;; esac
  echo "$z"
}
page_answers() {   # page_answers PORT: does the box's page answer there, over HTTP? An open port alone says
  # nothing: Docker opens it before the box listens. Any answer counts (with a password set the page says 401).
  ( exec 3<>"/dev/tcp/127.0.0.1/$1" || exit 1
    printf 'GET / HTTP/1.0\r\nHost: localhost\r\n\r\n' >&3
    IFS= read -t 5 -r first <&3 || exit 1
    while IFS= read -t 5 -r rest <&3; do :; done   # the rest is read to its end, so that the box can send it all
    case "$first" in HTTP/*) exit 0 ;; esac
    exit 1 ) 2>/dev/null
}
waits() {   # waits PORT SECONDS: true as soon as the page answers there; false when it has not answered after
  # that many seconds by the clock. One try can take five seconds and more, so tries alone are not counted.
  # A try takes a second at least: the count of tries beside the clock never ends the wait before the clock does.
  local i=0 end=$((SECONDS + $2))
  while [ "$SECONDS" -lt "$end" ] && [ "$i" -lt "$2" ]; do
    if page_answers "$1"; then return 0; fi
    sleep 1; i=$((i + 1))
  done
  return 1
}
checksum() {   # the SHA-256 of a file: sha256sum on Linux, shasum on a Mac
  if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi
}
in_image() { sed -n "s/^$1=//p" "$HERE/IMAGE" | tr -d '\r' | head -1; }   # a value from the file IMAGE
kind() {   # this computer's kind: amd64 (Intel and AMD) or arm64 (ARM). Docker is asked, because Docker runs the box
  case "$(docker info --format '{{.Architecture}}' 2>/dev/null)" in
    x86_64|amd64)  echo amd64; return ;;
    aarch64|arm64) echo arm64; return ;;
  esac
  case "$(uname -m)" in x86_64|amd64) echo amd64 ;; aarch64|arm64) echo arm64 ;; *) uname -m ;; esac
}
image_id() {   # the id of the image that Docker holds under this version's name; nothing when it holds none
  local id
  id="$(docker image inspect --format '{{.Id}}' "$IMAGE" 2>/dev/null | head -1)"
  # asked a second way: should a Docker not describe an image made for another kind of computer, it still lists it
  [ -n "$id" ] || id="$(docker image ls --no-trunc --format '{{.ID}}' "$IMAGE" 2>/dev/null | head -1)"
  printf '%s\n' "$id"
}
image_fits() {   # is this version's image in Docker? Under its name, with the id that the file IMAGE names
  local id
  id="$(image_id)"
  [ -n "$id" ] || return 1
  [ "$id" = "$DIGEST" ] || [ "$id" = "$ID" ]
}
box_images() {   # every image of the box that Docker holds, one name per line: this version's, older versions',
  # and den-box:dev, which an installer before 0.2.0 built on this computer
  local repo="${IMAGE%:*}"
  { docker image ls --format '{{.Repository}}:{{.Tag}}' den-box 2>/dev/null
    if [ "$repo" != den-box ]; then docker image ls --format '{{.Repository}}:{{.Tag}}' "$repo" 2>/dev/null; fi
  } | sort -u
}

# The unpacked folder must be whole. These files lie beside this one in the archive, and all of them go into the
# program folder. The box itself is not among them: it is the image, which Docker keeps.
OURS="compose.yml VERSION IMAGE icon.svg README.txt LICENSE THIRD_PARTY.md uninstall-linux.sh install-linux.sh"
for f in $OURS; do
  if [ ! -f "$HERE/$f" ]; then
    t folder_incomplete name "$f"
    t unpack_again
    bye 1
  fi
done
VERSION="$(head -1 "$HERE/VERSION" | tr -d '[:space:]')"
IMAGE="$(in_image DEN_IMAGE)"   # the image's name with its version, as in den-box:0.2.0
if [ -z "$VERSION" ] || [ -z "$IMAGE" ]; then
  t folder_incomplete name IMAGE
  t unpack_again
  bye 1
fi

say "$(t step_docker)"
if ! command -v docker >/dev/null 2>&1; then
  t docker_missing
  if [ "$TTY" = 1 ]; then ask "$(t docker_install_ask)" "$(t yes_letter)"; else REPLY=n; fi
  if is_yes "$REPLY"; then
    if curl -fsSL https://get.docker.com -o /tmp/get-docker.sh && sudo sh /tmp/get-docker.sh; then
      sudo usermod -aG docker "$USER"
      t docker_relogin
      bye 0
    fi
    t docker_install_failed
    bye 1
  fi
  t docker_install_first
  t again
  bye 1
fi
if ! docker info >/dev/null 2>&1; then
  if docker info 2>&1 | grep -qi "permission denied"; then
    t docker_no_right
    line "sudo usermod -aG docker $USER"
    t relogin_again
  else
    # docker_not_running names Docker Desktop too, and Docker Desktop's own windows may ask the person to sign
    # in or to make an account at Docker. Denmates needs none: docker_no_account says so, in the words of the
    # installers for macOS and Windows.
    t docker_not_running
    line "sudo systemctl start docker"
    t docker_no_account
    t again
  fi
  bye 1
fi
if ! docker compose version >/dev/null 2>&1; then
  # the package has two names: docker-compose-v2 beside Ubuntu's own Docker (docker.io), docker-compose-plugin
  # beside Docker's own packages
  names="docker-compose-plugin docker-compose-v2"; pkg=""
  if dpkg -s docker.io >/dev/null 2>&1; then names="docker-compose-v2 docker-compose-plugin"; fi
  for p in $names; do
    if apt-cache show "$p" >/dev/null 2>&1; then pkg="$p"; break; fi
  done
  if [ -n "$pkg" ]; then
    t compose_apt
    line "sudo apt install $pkg"
  else
    t compose_page
  fi
  t again
  bye 1
fi
t docker_ready version "$(docker version --format '{{.Server.Version}}' 2>/dev/null)"

# Mates of an earlier install are here: keep them, or start anew? Without a keyboard they stay (--new starts anew).
# Nothing is changed yet; that comes when the image is there.
HAVE="$FOLDER"
if [ -z "$HAVE" ] && [ -f "$OLDENV" ]; then HAVE="$(sed -n 's/^DEN_FOLDER=//p' "$OLDENV")"; fi
HAVE="${HAVE:-$HOME/DENMATES}"
if [ "$NEW" = 0 ] && [ "$TTY" = 1 ] && [ -n "$(ls -A "$HAVE" 2>/dev/null)" ]; then
  echo
  t there_already folder "$HAVE"
  t choice_keep
  t choice_new
  ask "$(t choice_ask)" 1
  if [ "$REPLY" = 2 ]; then NEW=1; fi
fi

say "$(t step_language)"
if [ -z "$LANGUAGE" ] && [ "$NEW" = 0 ] && [ -f "$OLDENV" ]; then LANGUAGE="$(sed -n 's/^DEN_LANGUAGE=//p' "$OLDENV")"; fi
if [ -z "$LANGUAGE" ]; then
  case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
    de*) d=Deutsch ;; fr*) d=Français ;; es*) d=Español ;; it*) d=Italiano ;; nl*) d=Nederlands ;; *) d=English ;;
  esac
  if [ -n "$OLDLANG" ]; then d="$OLDLANG"; fi   # who starts anew is asked again, and Enter keeps the language
  if [ "$YES" = 0 ] && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ] && command -v zenity >/dev/null 2>&1; then
    LANGUAGE="$(zenity --list --title "Denmates" --text "$(t language_ask)" \
      --column "$(t language_word)" Deutsch Français Italiano English Español Nederlands 2>/dev/null)" || LANGUAGE="$d"
    LANGUAGE="${LANGUAGE:-$d}"
  else
    ask "$(t language_ask) (Deutsch, Français, Italiano, English, Español, ...)" "$d"
    LANGUAGE="$REPLY"
  fi
fi
LANGUAGE="$(lang_name "$LANGUAGE")"   # "de" or "German" becomes Deutsch: the page knows the five by these names
speak "$LANGUAGE"                     # from here on in the chosen language
t language_is language "$LANGUAGE"

# ---- the image: the box, built once and shipped. Nothing is built on this computer.
say "$(t step_image)"
# An update: another version is installed here. The person reads first, and again at the end, that what is theirs stays.
UPDATE=0
if [ "$NEW" = 1 ]; then
  t starts_anew
elif [ -f "$OLDENV" ] && [ "$(head -1 "$APPDIR/VERSION" 2>/dev/null | tr -d '[:space:]')" != "$VERSION" ]; then
  UPDATE=1
  t update_keeps
fi
# Which image: the one for this computer's kind. An ARM computer takes the image for Intel and AMD when this
# version has no other; Docker then runs it through its translation (PLATFORM goes into .env for compose.yml). The
# installer says nothing about it.
KIND="$(kind)"; KEY=""; FILE=""; PLATFORM=""
case "$KIND" in
  amd64) KEY=AMD64; FILE="$(in_image DEN_IMAGE_AMD64_FILE)" ;;
  arm64) KEY=ARM64; FILE="$(in_image DEN_IMAGE_ARM64_FILE)" ;;
esac
if [ -z "$FILE" ] && [ "$KIND" = arm64 ]; then
  KEY=AMD64; FILE="$(in_image DEN_IMAGE_AMD64_FILE)"
  if [ -n "$FILE" ]; then PLATFORM=linux/amd64; fi
fi
if [ -z "$FILE" ]; then
  t not_for_chip chip "$KIND"
  bye 1
fi
SHA="$(in_image "DEN_IMAGE_${KEY}_SHA256")"
DIGEST="$(in_image "DEN_IMAGE_${KEY}_DIGEST")"   # the image's id in a Docker that keeps its images with containerd
ID="$(in_image "DEN_IMAGE_${KEY}_ID")"           # and in a Docker that keeps them the older way
# Where it comes from, in this order: it is in Docker already; its file lies in this folder, or in one of the
# two folders above it (where a second download lies); it is fetched by its name. Until one of these has
# worked, nothing on this computer is changed.
TOOK=0   # 1 when this run brought the image into Docker
if image_fits; then
  t image_there version "$VERSION"
else
  FOUND=""
  for d in "$HERE" "$(dirname "$HERE")" "$(dirname "$(dirname "$HERE")")"; do
    if [ -z "$FOUND" ] && [ -f "$d/$FILE" ]; then FOUND="$d/$FILE"; fi
  done
  if [ -n "$FOUND" ]; then
    t image_loading file "$FILE"
    if [ "$(checksum "$FOUND")" != "$SHA" ]; then
      t image_damaged file "$FOUND"
      bye 1
    fi
    SAID="$(docker load -i "$FOUND" 2>&1)"; CODE=$?
    # The file is the one IMAGE names (its checksum) and Docker has loaded it: an image under this version's
    # name is enough. Its id is not compared here, because another Docker may know the same image by another id.
    if [ "$CODE" = 0 ] && [ -z "$(image_id)" ]; then CODE=1; fi
  else
    t image_fetching
    if [ -n "$PLATFORM" ]; then
      SAID="$(docker pull --platform "$PLATFORM" "$IMAGE" 2>&1)"; CODE=$?
    else
      SAID="$(docker pull "$IMAGE" 2>&1)"; CODE=$?
    fi
    # what came by the name must be this version's image: here its id is compared
    if [ "$CODE" = 0 ] && ! image_fits; then CODE=1; fi
  fi
  if [ "$CODE" != 0 ]; then
    case "$SAID" in
      *"o space left on device"*)   # Docker's own words for a full disk, the same in every language
        t disk_full
        t again
        bye 1 ;;
    esac
    if [ -n "$FOUND" ]; then
      printf '%s\n' "$SAID"
      t image_not_loaded
    else
      t image_missing file "$FILE" folder "$HERE"
      t again
    fi
    bye 1
  fi
  TOOK=1
fi

# The same version again: when its box runs from this image, its page answers and its icon is there, nothing is
# changed. Without the icon the run goes on as an install: a run that ended before its last step never made it.
APPS="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
if [ "$TOOK" = 0 ] && [ "$ASKED" = 0 ] && [ "$NEW" = 0 ] && [ -f "$OLDENV" ] && [ -f "$APPDIR/compose.yml" ] && [ -f "$APPS/den.desktop" ] \
   && [ "$(head -1 "$APPDIR/VERSION" 2>/dev/null | tr -d '[:space:]')" = "$VERSION" ]; then
  OLDPORT="$(sed -n 's/^DEN_PORT=//p' "$OLDENV")"
  if [ -n "$OLDPORT" ] && [ "$(docker inspect --format '{{.State.Running}} {{.Config.Image}}' den-box 2>/dev/null)" = "true $IMAGE" ] \
     && page_answers "$OLDPORT"; then
    t up_to_date version "$VERSION" url "http://localhost:$OLDPORT"
    if [ "$OPEN" = 1 ]; then xdg-open "http://localhost:$OLDPORT" >/dev/null 2>&1 || true; fi
    bye 0
  fi
fi

say "$(t step_place)"
# the Mates' folder: the one of an earlier install, else ~/DENMATES
GIVEN="$FOLDER"; RENAMED=0
if [ -z "$FOLDER" ] && [ -f "$OLDENV" ]; then FOLDER="$(sed -n 's/^DEN_FOLDER=//p' "$OLDENV")"; fi
FOLDER="${FOLDER:-$HOME/DENMATES}"
ASIDE=""
if [ "$NEW" = 1 ]; then
  # Start anew: the Mates' folder is put aside under a name with today's date, and what the box keeps for itself
  # (sign-ins, keys, settings, its place in Tailscale) goes with its volume. The folder comes first: when it cannot be
  # renamed, the box is started again and everything is as it was. Nothing in the folder is deleted.
  docker stop den-box >/dev/null 2>&1 || true
  if [ -n "$(ls -A "$FOLDER" 2>/dev/null)" ]; then
    ASIDE="${FOLDER%/}-$(date +%Y-%m-%d)"; i=2
    while [ -e "$ASIDE" ]; do ASIDE="${FOLDER%/}-$(date +%Y-%m-%d)-$i"; i=$((i + 1)); done
    if ! mv "${FOLDER%/}" "$ASIDE" 2>/dev/null; then
      docker start den-box >/dev/null 2>&1 || true
      t not_aside folder "$FOLDER"
      t again
      bye 1
    fi
  fi
  docker rm -f den-box >/dev/null 2>&1 || true
  docker volume rm den-box-home >/dev/null 2>&1 || true
  if docker volume inspect den-box-home >/dev/null 2>&1; then t signins_stay; fi
  if [ -z "$GIVEN" ] && [ "$FOLDER" = "$HOME/DEN" ]; then FOLDER="$HOME/DENMATES"; fi
# an earlier install kept them in ~/DEN: that folder gets its new name, with everything in it
elif [ -z "$GIVEN" ] && [ "$FOLDER" = "$HOME/DEN" ] && [ -d "$HOME/DEN" ]; then
  if [ -e "$HOME/DENMATES" ]; then
    t both_folders old "$HOME/DEN" new "$HOME/DENMATES"
  else
    docker stop den-box >/dev/null 2>&1 || true
    if mv "$HOME/DEN" "$HOME/DENMATES"; then
      FOLDER="$HOME/DENMATES"; RENAMED=1
      t folder_renamed
    else
      t folder_not_renamed old "$HOME/DEN"
    fi
  fi
fi
mkdir -p "$FOLDER" "$APPDIR"
# An update: a box of another version is installed. What it needs to start again is kept in the folder
# "before" until the new page answers: its files, and the two files that this run writes anew (.env and the
# file that opens the page). The volume and the Mates' folder are not touched by an update.
BEFORE=""; KEPT="$OURS .env den-open.sh"
WAS="$(docker inspect --format '{{.Config.Image}}' den-box 2>/dev/null | head -1)"
if [ "$HERE" != "$APPDIR" ] && [ -f "$APPDIR/compose.yml" ] && [ -n "$WAS" ] && [ "$WAS" != "$IMAGE" ]; then
  BEFORE="$APPDIR/before"
  rm -rf "$BEFORE"; mkdir -p "$BEFORE"
  for f in $KEPT; do
    if [ -f "$APPDIR/$f" ]; then cp -p "$APPDIR/$f" "$BEFORE/$f"; fi
  done
fi
if [ "$HERE" != "$APPDIR" ]; then
  for f in $OURS; do cp "$HERE/$f" "$APPDIR/$f"; done
fi
# the port: keep the one of an earlier install; else the first free one from 7300
if [ -z "$PORT" ] && [ -f "$OLDENV" ]; then PORT="$(sed -n 's/^DEN_PORT=//p' "$OLDENV")"; fi
if [ -z "$PORT" ]; then   # a Denmates that already runs keeps its port
  PORT="$(docker port den-box 7300 2>/dev/null | sed -n 's/.*:\([0-9]*\)$/\1/p' | head -1)"
fi
if [ -z "$PORT" ]; then
  PORT=7300
  while port_open "$PORT" && [ "$PORT" -lt 7400 ]; do PORT=$((PORT + 1)); done
fi
# the time zone of this computer, so that a day in Denmates turns at your midnight; when it cannot be read,
# the one of an earlier install, else world time (UTC)
ZONE="$(zone)"
if [ -z "$ZONE" ] && [ -f "$OLDENV" ]; then ZONE="$(sed -n 's/^DEN_TZ=//p' "$OLDENV")"; fi
# .env: this installer's own five lines anew, and every other line of an earlier .env as it is (a person's own
# lines, as DEN_HOSTS for the home network)
{ printf 'DEN_FOLDER=%s\nDEN_PORT=%s\nDEN_LANGUAGE=%s\nDEN_TZ=%s\nDEN_PLATFORM=%s\n' "$FOLDER" "$PORT" "$LANGUAGE" "$ZONE" "$PLATFORM"
  if [ -f "$OLDENV" ]; then grep -v -E '^(DEN_FOLDER|DEN_PORT|DEN_LANGUAGE|DEN_TZ|DEN_PLATFORM)=' "$OLDENV"; fi
} > "$APPDIR/.env.new"
mv "$APPDIR/.env.new" "$APPDIR/.env"
URL="http://localhost:$PORT"
# the one sentence the file below says, in the chosen language and written so that the shell reads it back as it is
OPEN_SAYS="$(printf '%q' "$(t open_in_browser url "$URL")")"
# The file waits for the page as this installer does: until it answers over HTTP, 120 seconds at most. For that
# it gets the two functions above as they stand here (declare -f writes them out).
{ cat <<'EOF'
#!/usr/bin/env bash
# Start Denmates if it is not running, wait until its page answers, then open the page.
EOF
  declare -f page_answers waits
  cat <<EOF
cd "$APPDIR" && docker compose -p den-box up -d >/dev/null 2>&1
waits $PORT 120
xdg-open "$URL" >/dev/null 2>&1 || echo $OPEN_SAYS
EOF
} > "$APPDIR/den-open.sh"
chmod +x "$APPDIR/den-open.sh" "$APPDIR/install-linux.sh" "$APPDIR/uninstall-linux.sh" 2>/dev/null
t program_in dir "$APPDIR"
t mates_in folder "$FOLDER"
if [ -n "$ASIDE" ]; then t put_aside folder "$ASIDE"; fi
if [ -n "$ZONE" ]; then t zone_is zone "$ZONE"; else t zone_unknown; fi

say "$(t step_start version "$VERSION")"
STARTED=0; UP=0
if ( cd "$APPDIR" && docker compose -p den-box up -d ); then STARTED=1; fi
if [ "$STARTED" = 1 ] && waits "$PORT" 120; then UP=1; fi
if [ "$UP" = 0 ] && [ -n "$BEFORE" ]; then
  # The new version did not start. Its last lines are kept in a file, the files of the version before come
  # back, .env among them, and that version is started again.
  WHY=""
  if [ "$STARTED" = 1 ]; then
    WHY="$APPDIR/update-failed.txt"
    docker logs --tail 100 den-box > "$WHY" 2>&1
  fi
  for f in $KEPT; do
    if [ -f "$BEFORE/$f" ]; then cp -p "$BEFORE/$f" "$APPDIR/$f"; else rm -f "$APPDIR/$f"; fi
  done
  rm -rf "$BEFORE"
  # .env is the one of the version before again. Two things follow from this run: .env names the Mates' folder
  # by its new name when it got that name above, and the version before answers on the port that .env names.
  if [ "$RENAMED" = 1 ] && [ -f "$APPDIR/.env" ]; then
    { printf 'DEN_FOLDER=%s\n' "$FOLDER"; grep -v '^DEN_FOLDER=' "$APPDIR/.env"; } > "$APPDIR/.env.new"
    mv "$APPDIR/.env.new" "$APPDIR/.env"
  fi
  OLDPORT="$(sed -n 's/^DEN_PORT=//p' "$APPDIR/.env" 2>/dev/null | head -1)"
  if [ -n "$OLDPORT" ]; then PORT="$OLDPORT"; URL="http://localhost:$PORT"; fi
  ( cd "$APPDIR" && docker compose -p den-box up -d --no-build ) >/dev/null 2>&1
  if waits "$PORT" 120; then
    if [ "$TOOK" = 1 ]; then docker image rm "$IMAGE" >/dev/null 2>&1; fi   # the new image goes, as it came
    t update_back url "$URL"
    if [ -n "$WHY" ]; then t update_why file "$WHY"; fi
    bye 1
  fi
fi
if [ "$UP" = 0 ]; then
  if [ "$STARTED" = 0 ]; then
    t start_failed
  else
    t page_silent
    line "docker logs den-box"
  fi
  bye 1
fi

say "$(t step_open)"
# The new page answers. Only now what a version before left goes: its files, what an installer before 0.2.0
# copied here to build the box, and every other image of the box.
rm -rf "${APPDIR:?}/before" "$APPDIR/update-failed.txt" "$APPDIR/Dockerfile" "$APPDIR/.dockerignore"
for d in server template beasts bin image design; do rm -rf "${APPDIR:?}/$d"; done
{ box_images; echo "$WAS"; } | sort -u | while read -r old; do   # $WAS: the image the box ran from before
  if [ -n "$old" ] && [ "$old" != "$IMAGE" ]; then docker image rm "$old" >/dev/null 2>&1; fi
done
mkdir -p "$APPS"
cat > "$APPS/den.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Denmates
Comment=$(t icon_comment)
Exec=$APPDIR/den-open.sh
Icon=$APPDIR/icon.svg
Terminal=false
Categories=Utility;
EOF
DESK="$(xdg-user-dir DESKTOP 2>/dev/null || true)"
if [ -n "$DESK" ] && [ -d "$DESK" ] && [ "$DESK" != "$HOME" ]; then
  cp "$APPS/den.desktop" "$DESK/den.desktop" && chmod +x "$DESK/den.desktop"
  gio set "$DESK/den.desktop" metadata::trusted true 2>/dev/null || true
fi
echo
t running url "$URL"
t icon_added
if [ "$UPDATE" = 1 ]; then t update_done version "$VERSION"; else t first_start; fi
t remove_how
line "bash $APPDIR/uninstall-linux.sh"
if [ "$OPEN" = 1 ]; then xdg-open "$URL" >/dev/null 2>&1 || true; fi
bye 0
