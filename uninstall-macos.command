#!/bin/bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Remove Denmates from this Mac.
#   Double click this file. Or in Terminal:  bash uninstall-macos.command [--all] [--yes]
#   --all: also delete the sign-ins, keys and AI programs kept by the box.   --yes: ask nothing.
# It stops and removes the box, its images (every version's), its program files and the file "Denmates" on the
# desktop, and says what it leaves. When Docker does not start or the box stays in Docker, it says so and
# removes nothing more: start it again then. The folder of your Mates (~/DENMATES) is never deleted.
# It speaks the language Denmates was installed with (German, French, Italian, English or Spanish), else the Mac's.
#
# If macOS does not open this file: see the first lines of install-macos.command.
# Written for the bash every Mac has (3.2). Not yet run on a Mac.
set -u
APPDIR="$HOME/.local/share/den"
PATH="$PATH:/usr/local/bin:/opt/homebrew/bin:$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin"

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

ask_remove|en|Remove Denmates from this Mac? Your Mates and their files stay. (y/n)
ask_remove|de|Denmates von diesem Mac entfernen? Deine Mates und ihre Dateien bleiben. (j/n)
ask_remove|fr|Supprimer Denmates de ce Mac ? Vos Mates et leurs fichiers restent. (o/n)
ask_remove|es|¿Quitar Denmates de este Mac? Tus Mates y sus archivos se quedan. (s/n)
ask_remove|it|Togliere Denmates da questo Mac? I tuoi Mates e i loro file restano. (s/n)

nothing_removed|en|Nothing was removed.
nothing_removed|de|Nichts wurde entfernt.
nothing_removed|fr|Rien n'a été supprimé.
nothing_removed|es|No se ha quitado nada.
nothing_removed|it|Non è stato tolto niente.

ask_keys|en|Also delete the sign-ins and keys that Denmates keeps? (y/n)
ask_keys|de|Auch die Anmeldungen und Keys löschen, die Denmates aufbewahrt? (j/n)
ask_keys|fr|Supprimer aussi les connexions et les clés que Denmates garde ? (o/n)
ask_keys|es|¿Borrar también los inicios de sesión y las claves que guarda Denmates? (s/n)
ask_keys|it|Eliminare anche gli accessi e le chiavi che Denmates conserva? (s/n)

docker_starting|en|Docker is not running. Docker Desktop is starting. Please wait ...
docker_starting|de|Docker läuft nicht. Docker Desktop startet. Bitte warte ...
docker_starting|fr|Docker n'est pas démarré. Docker Desktop démarre. Veuillez patienter ...
docker_starting|es|Docker no está en marcha. Docker Desktop se está iniciando. Espera, por favor ...
docker_starting|it|Docker non è in funzione. Docker Desktop si sta avviando. Aspetta ...

docker_not_started|en|Docker did not start. So Denmates could not be removed from it.
docker_not_started|de|Docker ist nicht gestartet. Darum ließ sich Denmates dort nicht entfernen.
docker_not_started|fr|Docker n'a pas démarré. Denmates n'a donc pas pu en être supprimé.
docker_not_started|es|Docker no se ha iniciado. Por eso no se pudo quitar Denmates de él.
docker_not_started|it|Docker non è partito. Per questo non posso togliere Denmates da lì.

docker_open_again|en|Open Docker Desktop and wait until it says it is running. Then start this file again.
docker_open_again|de|Öffne Docker Desktop und warte, bis es meldet, dass es läuft. Starte dann diese Datei noch einmal.
docker_open_again|fr|Ouvrez Docker Desktop et attendez qu'il indique qu'il est en marche. Relancez ensuite ce fichier.
docker_open_again|es|Abre Docker Desktop y espera hasta que indique que está en marcha. Después, inicia este archivo otra vez.
docker_open_again|it|Apri Docker Desktop e aspetta finché non dice che è in funzione. Poi avvia di nuovo questo file.

box_not_removed|en|The box could not be removed from Docker.
box_not_removed|de|Die Box ließ sich nicht aus Docker entfernen.
box_not_removed|fr|La boîte n'a pas pu être supprimée de Docker.
box_not_removed|es|No se pudo quitar la caja de Docker.
box_not_removed|it|Non riesco a togliere la scatola da Docker.

docker_absent|en|Docker is not installed. Only the program files and the file on the desktop are removed.
docker_absent|de|Docker ist nicht installiert. Nur die Programmdateien und die Datei auf dem Schreibtisch werden entfernt.
docker_absent|fr|Docker n'est pas installé. Seuls les fichiers du programme et le fichier sur le bureau sont supprimés.
docker_absent|es|Docker no está instalado. Solo se quitan los archivos del programa y el archivo del escritorio.
docker_absent|it|Docker non è installato. Tolgo solo i file del programma e il file sulla scrivania.

removed|en|Denmates is removed.
removed|de|Denmates ist entfernt.
removed|fr|Denmates est supprimé.
removed|es|Denmates se ha quitado.
removed|it|Denmates è stato tolto.

still_here|en|Still on this Mac:
still_here|de|Noch auf diesem Mac:
still_here|fr|Encore sur ce Mac :
still_here|es|Sigue en este Mac:
still_here|it|Ancora su questo Mac:

left_mates|en|Your Mates and their files: {folder}
left_mates|de|Deine Mates und ihre Dateien: {folder}
left_mates|fr|Vos Mates et leurs fichiers : {folder}
left_mates|es|Tus Mates y sus archivos: {folder}
left_mates|it|I tuoi Mates e i loro file: {folder}

left_keys|en|The sign-ins and keys, kept for a new install. To delete them, type in Terminal: docker volume rm den-box-home
left_keys|de|Die Anmeldungen und Keys, aufbewahrt für eine neue Installation. Zum Löschen gib im Terminal ein: docker volume rm den-box-home
left_keys|fr|Les connexions et les clés, gardées pour une nouvelle installation. Pour les supprimer, saisissez dans le Terminal : docker volume rm den-box-home
left_keys|es|Los inicios de sesión y las claves, guardados para una nueva instalación. Para borrarlos, escribe en el Terminal: docker volume rm den-box-home
left_keys|it|Gli accessi e le chiavi, conservati per una nuova installazione. Per eliminarli, scrivi nel Terminale: docker volume rm den-box-home

left_keys_failed|en|The sign-ins and keys. They could not be deleted. To delete them, type in Terminal: docker volume rm den-box-home
left_keys_failed|de|Die Anmeldungen und Keys. Sie ließen sich nicht löschen. Zum Löschen gib im Terminal ein: docker volume rm den-box-home
left_keys_failed|fr|Les connexions et les clés. Elles n'ont pas pu être supprimées. Pour les supprimer, saisissez dans le Terminal : docker volume rm den-box-home
left_keys_failed|es|Los inicios de sesión y las claves. No se pudieron borrar. Para borrarlos, escribe en el Terminal: docker volume rm den-box-home
left_keys_failed|it|Gli accessi e le chiavi. Non sono riuscito a eliminarli. Per eliminarli, scrivi nel Terminale: docker volume rm den-box-home

left_docker|en|Docker Desktop, the program in which Denmates ran.
left_docker|de|Docker Desktop, das Programm, in dem Denmates lief.
left_docker|fr|Docker Desktop, le programme dans lequel Denmates fonctionnait.
left_docker|es|Docker Desktop, el programa en el que funcionaba Denmates.
left_docker|it|Docker Desktop, il programma in cui girava Denmates.

left_folder|en|The folder you unpacked, and the file you downloaded.
left_folder|de|Der entpackte Ordner und die heruntergeladene Datei.
left_folder|fr|Le dossier décompressé et le fichier téléchargé.
left_folder|es|La carpeta descomprimida y el archivo descargado.
left_folder|it|La cartella estratta e il file scaricato.

tailscale_note|en|If you connected Denmates to Tailscale: its device is still in your Tailscale list of machines. Remove it there.
tailscale_note|de|Falls du Denmates mit Tailscale verbunden hast: Sein Gerät steht noch in deiner Geräteliste bei Tailscale. Entferne es dort.
tailscale_note|fr|Si vous avez connecté Denmates à Tailscale : son appareil figure encore dans votre liste d'appareils Tailscale. Supprimez-le là-bas.
tailscale_note|es|Si conectaste Denmates a Tailscale: su dispositivo sigue en tu lista de dispositivos de Tailscale. Quítalo allí.
tailscale_note|it|Se avevi collegato Denmates a Tailscale, il suo dispositivo è ancora nel tuo elenco di dispositivi di Tailscale. Toglilo da lì.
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

# the language of the install; when it is not known, the Mac's own: its first language, as in "de-CH"
OLDLANG="$(sed -n 's/^DEN_LANGUAGE=//p' "$APPDIR/.env" 2>/dev/null)"
MACLANG="$(defaults read -g AppleLanguages 2>/dev/null | sed -n 's/^[^a-zA-Z]*\([a-zA-Z][a-zA-Z]*\).*$/\1/p' | head -1)"
speak "${OLDLANG:-${MACLANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}}"
ALL=0; YES=0
while [ $# -gt 0 ]; do
  case "$1" in
    --all) ALL=1; shift ;;
    --yes) YES=1; shift ;;
    *) t unknown_option opt "$1"; exit 2 ;;
  esac
done
TTY=0; [ -t 0 ] && [ "$YES" = 0 ] && TTY=1
item() { printf '  - %s\n' "$*"; }
is_yes() { case "$1" in [yYjJoOsS]*) return 0 ;; esac; return 1; }   # yes, ja, oui, sí, sì
bye() { [ "$TTY" = 1 ] && read -r -p "$(t press_enter)" _; exit "$1"; }
docker_ok() { docker info >/dev/null 2>&1; }

FOLDER="$(sed -n 's/^DEN_FOLDER=//p' "$APPDIR/.env" 2>/dev/null)"
if [ "$TTY" = 1 ]; then
  read -r -p "$(t ask_remove) [n] " REPLY
  if ! is_yes "$REPLY"; then t nothing_removed; bye 0; fi
  if [ "$ALL" = 0 ]; then
    read -r -p "$(t ask_keys) [n] " REPLY
    if is_yes "$REPLY"; then ALL=1; fi
  fi
fi

DOCKER=0; VOLUME=0
if command -v docker >/dev/null 2>&1; then
  DOCKER=1
  if ! docker_ok && open -a Docker >/dev/null 2>&1; then   # false when the Mac finds no Docker Desktop to start
    t docker_starting
    i=0; while [ "$i" -lt 90 ] && ! docker_ok; do sleep 2; i=$((i + 1)); done
  fi
  if ! docker_ok; then
    t docker_not_started
    t docker_open_again
    bye 1
  fi
  if [ -f "$APPDIR/compose.yml" ]; then ( cd "$APPDIR" && docker compose -p den-box down >/dev/null 2>&1 ); fi
  docker rm -f den-box >/dev/null 2>&1
  # The box is still in Docker: it is said, and nothing more is removed, so that this file can be started again.
  if docker container inspect den-box >/dev/null 2>&1; then
    t box_not_removed
    t docker_open_again
    bye 1
  fi
  # Every image of the box goes: this version's, older versions', and den-box:dev, which an installer before
  # 0.2.0 built on this Mac. The name of this version's image stands in the file IMAGE.
  REPO="$(sed -n 's/^DEN_IMAGE=//p' "$APPDIR/IMAGE" 2>/dev/null | tr -d '\r' | head -1)"; REPO="${REPO%:*}"
  { docker image ls --format '{{.Repository}}:{{.Tag}}' den-box 2>/dev/null
    if [ -n "$REPO" ] && [ "$REPO" != den-box ]; then docker image ls --format '{{.Repository}}:{{.Tag}}' "$REPO" 2>/dev/null; fi
  } | sort -u | while read -r old; do docker image rm "$old" >/dev/null 2>&1; done
  if [ "$ALL" = 1 ]; then docker volume rm den-box-home >/dev/null 2>&1; fi
  if docker volume inspect den-box-home >/dev/null 2>&1; then VOLUME=1; fi
else
  t docker_absent
fi
rm -f "$HOME/Desktop/Denmates.command"
rm -rf "${APPDIR:?}"

echo
t removed
t still_here
item "$(t left_mates folder "${FOLDER:-$HOME/DENMATES}")"
if [ "$VOLUME" = 1 ]; then   # asked to go, they are not "kept": they could not be deleted
  if [ "$ALL" = 1 ]; then item "$(t left_keys_failed)"; else item "$(t left_keys)"; fi
fi
if [ "$DOCKER" = 1 ]; then
  item "$(t left_docker)"
fi
item "$(t left_folder)"
t tailscale_note
bye 0
