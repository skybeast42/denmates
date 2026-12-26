#!/usr/bin/env bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Remove Denmates from this computer:  bash uninstall-linux.sh [--all]
# Stops and removes the box, its images (every version's) and its program files, and says what it leaves.
# When Docker does not answer or the box stays in Docker, it says so and removes nothing more: run it again then.
# The folder of your Mates (~/DENMATES) is never deleted.
# With --all it also deletes the sign-ins, keys and AI programs kept by the box.
# It speaks the language Denmates was installed with (German, French, Italian, English or Spanish), else the computer's.
APPDIR="${XDG_DATA_HOME:-$HOME/.local/share}/den"
FOLDER="$(sed -n 's/^DEN_FOLDER=//p' "$APPDIR/.env" 2>/dev/null)"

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
docker_silent|en|Docker does not answer. Nothing was removed.
docker_silent|de|Docker antwortet nicht. Nichts wurde entfernt.
docker_silent|fr|Docker ne répond pas. Rien n'a été supprimé.
docker_silent|es|Docker no responde. No se ha quitado nada.
docker_silent|it|Docker non risponde. Non è stato tolto niente.

box_not_removed|en|The box could not be removed from Docker.
box_not_removed|de|Die Box ließ sich nicht aus Docker entfernen.
box_not_removed|fr|La boîte n'a pas pu être supprimée de Docker.
box_not_removed|es|No se pudo quitar la caja de Docker.
box_not_removed|it|Non riesco a togliere la scatola da Docker.

docker_start_how|en|Start Docker with this line, or open Docker Desktop:
docker_start_how|de|Starte Docker mit dieser Zeile oder öffne Docker Desktop:
docker_start_how|fr|Démarrez Docker avec cette ligne, ou ouvrez Docker Desktop :
docker_start_how|es|Inicia Docker con esta línea o abre Docker Desktop:
docker_start_how|it|Avvia Docker con questa riga o apri Docker Desktop:

again|en|Then start this file again.
again|de|Starte dann diese Datei noch einmal.
again|fr|Relancez ensuite ce fichier.
again|es|Después, inicia este archivo otra vez.
again|it|Poi avvia di nuovo questo file.

keys_deleted|en|The sign-ins and keys are deleted.
keys_deleted|de|Die Anmeldungen und Keys sind gelöscht.
keys_deleted|fr|Les connexions et les clés sont supprimées.
keys_deleted|es|Se han borrado los inicios de sesión y las claves.
keys_deleted|it|Gli accessi e le chiavi sono stati eliminati.

removed|en|Denmates is removed.
removed|de|Denmates ist entfernt.
removed|fr|Denmates est supprimé.
removed|es|Denmates se ha quitado.
removed|it|Denmates è stato tolto.

still_here|en|Still on this computer:
still_here|de|Noch auf diesem Computer:
still_here|fr|Encore sur cet ordinateur :
still_here|es|Sigue en este ordenador:
still_here|it|Ancora su questo computer:

left_mates|en|Your Mates and their files: {folder}
left_mates|de|Deine Mates und ihre Dateien: {folder}
left_mates|fr|Vos Mates et leurs fichiers : {folder}
left_mates|es|Tus Mates y sus archivos: {folder}
left_mates|it|I tuoi Mates e i loro file: {folder}

left_keys|en|The sign-ins and keys, kept for a new install. To delete them, type: docker volume rm den-box-home
left_keys|de|Die Anmeldungen und Keys, aufbewahrt für eine neue Installation. Zum Löschen gib ein: docker volume rm den-box-home
left_keys|fr|Les connexions et les clés, gardées pour une nouvelle installation. Pour les supprimer, saisissez : docker volume rm den-box-home
left_keys|es|Los inicios de sesión y las claves, guardados para una nueva instalación. Para borrarlos, escribe: docker volume rm den-box-home
left_keys|it|Gli accessi e le chiavi, conservati per una nuova installazione. Per eliminarli, scrivi: docker volume rm den-box-home

left_keys_failed|en|The sign-ins and keys. They could not be deleted. To delete them, type: docker volume rm den-box-home
left_keys_failed|de|Die Anmeldungen und Keys. Sie ließen sich nicht löschen. Zum Löschen gib ein: docker volume rm den-box-home
left_keys_failed|fr|Les connexions et les clés. Elles n'ont pas pu être supprimées. Pour les supprimer, saisissez : docker volume rm den-box-home
left_keys_failed|es|Los inicios de sesión y las claves. No se pudieron borrar. Para borrarlos, escribe: docker volume rm den-box-home
left_keys_failed|it|Gli accessi e le chiavi. Non sono riuscito a eliminarli. Per eliminarli, scrivi: docker volume rm den-box-home

left_docker|en|Docker, the program in which Denmates ran.
left_docker|de|Docker, das Programm, in dem Denmates lief.
left_docker|fr|Docker, le programme dans lequel Denmates fonctionnait.
left_docker|es|Docker, el programa en el que funcionaba Denmates.
left_docker|it|Docker, il programma in cui girava Denmates.

left_group|en|Your user {user} is in the group docker, which may use Docker. The installer may have put it there. To take it out, type: sudo gpasswd -d {user} docker
left_group|de|Dein Benutzer {user} ist in der Gruppe docker, die Docker verwenden darf. Vielleicht hat ihn die Installation dort eingetragen. Zum Austragen gib ein: sudo gpasswd -d {user} docker
left_group|fr|Votre utilisateur {user} fait partie du groupe docker, qui a le droit d'utiliser Docker. L'installation l'y a peut-être ajouté. Pour l'en retirer, saisissez : sudo gpasswd -d {user} docker
left_group|es|Tu usuario {user} está en el grupo docker, que puede usar Docker. Puede que la instalación lo haya puesto ahí. Para sacarlo, escribe: sudo gpasswd -d {user} docker
left_group|it|Il tuo utente {user} è nel gruppo docker, che può usare Docker. Forse ce l'ha messo l'installazione. Per toglierlo, scrivi: sudo gpasswd -d {user} docker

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

# the language of the install; when it is not known, the computer's own
OLDLANG="$(sed -n 's/^DEN_LANGUAGE=//p' "$APPDIR/.env" 2>/dev/null)"
speak "${OLDLANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
item() { printf '  - %s\n' "$*"; }
line() { printf '    %s\n' "$*"; }   # a line to type: the same in every language
ME="${USER:-$(id -un 2>/dev/null)}"
ALL=0; if [ "${1:-}" = "--all" ]; then ALL=1; fi

DOCKER=0; VOLUME=0
if command -v docker >/dev/null 2>&1; then
  DOCKER=1
  # Docker is there and does not answer: nothing of the box can be removed. It is said, and nothing is removed,
  # so that this file can be run again when Docker runs.
  if ! docker info >/dev/null 2>&1; then
    t docker_silent
    t docker_start_how
    line "sudo systemctl start docker"
    t again
    exit 1
  fi
  if [ -f "$APPDIR/compose.yml" ]; then ( cd "$APPDIR" && docker compose -p den-box down >/dev/null 2>&1 ); fi
  docker rm -f den-box >/dev/null 2>&1
  # The box is still in Docker: it is said, and nothing more is removed.
  if docker container inspect den-box >/dev/null 2>&1; then
    t box_not_removed
    t docker_start_how
    line "sudo systemctl restart docker"
    t again
    exit 1
  fi
  # Every image of the box goes: this version's, older versions', and den-box:dev, which an installer before
  # 0.2.0 built on this computer. The name of this version's image stands in the file IMAGE.
  REPO="$(sed -n 's/^DEN_IMAGE=//p' "$APPDIR/IMAGE" 2>/dev/null | tr -d '\r' | head -1)"; REPO="${REPO%:*}"
  { docker image ls --format '{{.Repository}}:{{.Tag}}' den-box 2>/dev/null
    if [ -n "$REPO" ] && [ "$REPO" != den-box ]; then docker image ls --format '{{.Repository}}:{{.Tag}}' "$REPO" 2>/dev/null; fi
  } | sort -u | while read -r old; do docker image rm "$old" >/dev/null 2>&1; done
  if [ "$ALL" = 1 ] && docker volume rm den-box-home >/dev/null 2>&1; then t keys_deleted; fi
  if docker volume inspect den-box-home >/dev/null 2>&1; then VOLUME=1; fi
fi
rm -f "${XDG_DATA_HOME:-$HOME/.local/share}/applications/den.desktop"
DESK="$(xdg-user-dir DESKTOP 2>/dev/null || true)"; [ -n "$DESK" ] && rm -f "$DESK/den.desktop"
rm -rf "${APPDIR:?}"

echo
t removed
t still_here
item "$(t left_mates folder "${FOLDER:-$HOME/DENMATES}")"
if [ "$VOLUME" = 1 ]; then   # with --all they were to go: then they are not "kept", they could not be deleted
  if [ "$ALL" = 1 ]; then item "$(t left_keys_failed)"; else item "$(t left_keys)"; fi
fi
if [ "$DOCKER" = 1 ]; then
  item "$(t left_docker)"
fi
# the installer may have put the person's user into the group docker (usermod -aG docker), when it installed Docker
if id -nG "$ME" 2>/dev/null | tr ' ' '\n' | grep -q -x docker; then
  item "$(t left_group user "$ME")"
fi
item "$(t left_folder)"
t tailscale_note
