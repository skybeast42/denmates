#!/bin/bash
# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
# Denmates installer for macOS.
#   Double click this file. Or in Terminal:  bash install-macos.command
#   Options: --language NAME   --folder PATH   --port N   --yes (ask nothing: what is there stays)   --new (start anew)   --no-open (do not open the page)
# It checks Docker Desktop, asks your language, takes the image of Denmates, puts Denmates in
# ~/.local/share/den, starts it and puts a file "Denmates" on the desktop that opens it. When Docker Desktop
# is missing it asks, and on a yes it fetches Docker Desktop from Docker, starts Docker's own installer (the Mac
# asks for your password), opens Docker Desktop and waits until Docker answers. The image is the box
# itself, built once and shipped: nothing is built on this Mac. It is taken from Docker when it is there
# already, else from its file in this folder or in one of the two folders above, else by its name; which
# image, the file IMAGE beside this one says.
# Your Mates and their files live in ~/DENMATES. To update Denmates, run the installer of a newer version:
# it asks whether to keep what is there or to start anew. Your files are never deleted. When you keep it and the
# new version does not start, the version before runs again.
# It speaks German, French, Italian, English or Spanish: the Mac's language at first, then the chosen one
# (--language, an earlier install, the answer to its question). For any other language it speaks English.
#
# A Mac warns about a file from the internet that Apple does not know. If macOS does not open this file:
# open System Settings, Privacy & Security, scroll down to the line about install-macos.command and click
# "Open Anyway". Or open Terminal, type "bash " with the space, drag this file into the window, press Enter.
#
# Written for the bash every Mac has (3.2). First run on a Mac: 2026-12-25, version 0.2.0-e33e8f2.
set -u
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPDIR="$HOME/.local/share/den"
OLDENV="$APPDIR/.env"
# where Docker Desktop puts the docker command, should the Terminal not know it yet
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

unpack_again|en|Unpack the downloaded file again. Then start install-macos.command in the new folder.
unpack_again|de|Entpacke die heruntergeladene Datei noch einmal. Starte dann install-macos.command im neuen Ordner.
unpack_again|fr|Décompressez de nouveau le fichier téléchargé. Lancez ensuite install-macos.command dans le nouveau dossier.
unpack_again|es|Descomprime otra vez el archivo descargado. Después, inicia install-macos.command en la carpeta nueva.
unpack_again|it|Estrai di nuovo il file scaricato. Poi avvia install-macos.command nella nuova cartella.

step_docker|en|1/6 Checking Docker
step_docker|de|1/6 Docker prüfen
step_docker|fr|1/6 Vérification de Docker
step_docker|es|1/6 Comprobar Docker
step_docker|it|1/6 Controllo Docker

docker_missing|en|Docker Desktop is not installed. Docker is the program in which Denmates runs.
docker_missing|de|Docker Desktop ist nicht installiert. Docker ist das Programm, in dem Denmates läuft.
docker_missing|fr|Docker Desktop n'est pas installé. Docker est le programme dans lequel Denmates fonctionne.
docker_missing|es|Docker Desktop no está instalado. Docker es el programa en el que funciona Denmates.
docker_missing|it|Docker Desktop non è installato. Docker è il programma in cui gira Denmates.

docker_terms|en|Docker Desktop is Docker's program, under Docker's terms. You accept them in its own window.
docker_terms|de|Docker Desktop ist ein Programm von Docker und steht unter Dockers Bedingungen. Du stimmst ihnen in seinem eigenen Fenster zu.
docker_terms|fr|Docker Desktop est le programme de Docker, soumis aux conditions de Docker. Vous les acceptez dans sa propre fenêtre.
docker_terms|es|Docker Desktop es el programa de Docker y está sujeto a las condiciones de Docker. Las aceptas en su propia ventana.
docker_terms|it|Docker Desktop è un programma di Docker. Valgono le condizioni di Docker: le accetti nella sua finestra.

docker_free|en|It is free for personal use and for companies with fewer than 250 employees and less than 10 million US dollars in annual revenue.
docker_free|de|Es ist kostenlos für den privaten Gebrauch und für Firmen mit weniger als 250 Beschäftigten und weniger als 10 Millionen US-Dollar Jahresumsatz.
docker_free|fr|Il est gratuit pour un usage personnel et pour les entreprises de moins de 250 employés et de moins de 10 millions de dollars américains de chiffre d'affaires annuel.
docker_free|es|Es gratuito para uso personal y para empresas con menos de 250 empleados y menos de 10 millones de dólares estadounidenses de ingresos anuales.
docker_free|it|È gratuito per uso personale e per le aziende con meno di 250 dipendenti e meno di 10 milioni di dollari USA di fatturato annuo.

docker_paid|en|Larger companies and government bodies need a paid plan from Docker: https://docs.docker.com/subscription/desktop-license/
docker_paid|de|Größere Firmen und staatliche Stellen brauchen ein kostenpflichtiges Abo von Docker: https://docs.docker.com/subscription/desktop-license/
docker_paid|fr|Les entreprises plus grandes et les administrations publiques ont besoin d'un abonnement payant de Docker : https://docs.docker.com/subscription/desktop-license/
docker_paid|es|Las empresas más grandes y las administraciones públicas necesitan un plan de pago de Docker: https://docs.docker.com/subscription/desktop-license/
docker_paid|it|Alle aziende più grandi e agli enti pubblici serve un abbonamento a pagamento di Docker: https://docs.docker.com/subscription/desktop-license/

docker_install_ask|en|Fetch Docker Desktop from Docker and install it now? (y/n)
docker_install_ask|de|Docker Desktop jetzt von Docker holen und installieren? (j/n)
docker_install_ask|fr|Télécharger Docker Desktop chez Docker et l'installer maintenant ? (o/n)
docker_install_ask|es|¿Descargar Docker Desktop de Docker e instalarlo ahora? (s/n)
docker_install_ask|it|Scaricare ora Docker Desktop da Docker e installarlo? (s/n)

yes_letter|en|y
yes_letter|de|j
yes_letter|fr|o
yes_letter|es|s
yes_letter|it|s

docker_fetching|en|Fetching Docker Desktop from Docker. This can take a few minutes. Please wait ...
docker_fetching|de|Docker Desktop wird von Docker geholt. Das kann ein paar Minuten dauern. Bitte warte ...
docker_fetching|fr|Téléchargement de Docker Desktop chez Docker. Cela peut prendre quelques minutes. Veuillez patienter ...
docker_fetching|es|Descargando Docker Desktop de Docker. Puede tardar unos minutos. Espera, por favor ...
docker_fetching|it|Scarico Docker Desktop da Docker. Può richiedere qualche minuto. Aspetta ...

docker_password|en|The Mac now asks for your password. Type it and press Enter. Nothing appears while you type.
docker_password|de|Der Mac fragt jetzt nach deinem Passwort. Tippe es ein und drücke Enter. Beim Tippen erscheint nichts.
docker_password|fr|Le Mac demande maintenant votre mot de passe. Saisissez-le et appuyez sur Entrée. Rien ne s'affiche pendant la saisie.
docker_password|es|El Mac pide ahora tu contraseña. Escríbela y pulsa Intro. No aparece nada mientras escribes.
docker_password|it|Ora il Mac chiede la tua password. Scrivila e premi Invio. Mentre scrivi non compare niente.

docker_opens|en|Docker Desktop opens now. Accept Docker's terms in its window. This window waits until Docker is ready.
docker_opens|de|Docker Desktop öffnet sich jetzt. Stimme Dockers Bedingungen in seinem Fenster zu. Dieses Fenster wartet, bis Docker bereit ist.
docker_opens|fr|Docker Desktop s'ouvre maintenant. Acceptez les conditions de Docker dans sa fenêtre. Cette fenêtre attend que Docker soit prêt.
docker_opens|es|Docker Desktop se abre ahora. Acepta las condiciones de Docker en su ventana. Esta ventana espera hasta que Docker esté listo.
docker_opens|it|Ora si apre Docker Desktop. Accetta le condizioni di Docker nella sua finestra. Questa finestra aspetta che Docker sia pronto.

docker_no_account|en|If Docker Desktop asks you to sign in or sign up, skip that. Denmates needs no Docker account.
docker_no_account|de|Fragt Docker Desktop nach einer Anmeldung oder einem Konto, überspringe das. Denmates braucht kein Konto bei Docker.
docker_no_account|fr|Si Docker Desktop vous demande de vous connecter ou de créer un compte, passez cette étape. Denmates n'a pas besoin de compte Docker.
docker_no_account|es|Si Docker Desktop te pide iniciar sesión o crear una cuenta, omite ese paso. Denmates no necesita ninguna cuenta de Docker.
docker_no_account|it|Se Docker Desktop ti chiede di accedere o di creare un account, salta quel passo. Denmates non ha bisogno di un account Docker.

docker_not_ready|en|Docker Desktop is installed but not ready. Do what Docker Desktop asks.
docker_not_ready|de|Docker Desktop ist installiert, aber noch nicht bereit. Tu, was Docker Desktop verlangt.
docker_not_ready|fr|Docker Desktop est installé, mais il n'est pas prêt. Faites ce que Docker Desktop demande.
docker_not_ready|es|Docker Desktop está instalado, pero no está listo. Haz lo que Docker Desktop pida.
docker_not_ready|it|Docker Desktop è installato, ma non è pronto. Fai quello che chiede Docker Desktop.

docker_auto_failed|en|Docker Desktop could not be installed this way.
docker_auto_failed|de|Docker Desktop ließ sich auf diesem Weg nicht installieren.
docker_auto_failed|fr|Docker Desktop n'a pas pu être installé de cette façon.
docker_auto_failed|es|No se pudo instalar Docker Desktop de esta manera.
docker_auto_failed|it|Così non riesco a installare Docker Desktop.

docker_get|en|Get Docker Desktop here: https://www.docker.com/products/docker-desktop/
docker_get|de|Hier bekommst du Docker Desktop: https://www.docker.com/products/docker-desktop/
docker_get|fr|Vous trouvez Docker Desktop ici : https://www.docker.com/products/docker-desktop/
docker_get|es|Aquí encuentras Docker Desktop: https://www.docker.com/products/docker-desktop/
docker_get|it|Docker Desktop lo trovi qui: https://www.docker.com/products/docker-desktop/

chip_apple|en|This Mac has a chip from Apple (Apple Silicon). Take the download for Apple Silicon.
chip_apple|de|Dieser Mac hat einen Chip von Apple (Apple Silicon). Nimm den Download für Apple Silicon.
chip_apple|fr|Ce Mac a une puce Apple (Apple Silicon). Prenez le téléchargement pour Apple Silicon.
chip_apple|es|Este Mac tiene un chip de Apple (Apple Silicon). Elige la descarga para Apple Silicon.
chip_apple|it|Questo Mac ha un chip Apple (Apple Silicon). Prendi il download per Apple Silicon.

chip_intel|en|This Mac has a chip from Intel. Take the download for Intel.
chip_intel|de|Dieser Mac hat einen Chip von Intel. Nimm den Download für Intel.
chip_intel|fr|Ce Mac a une puce Intel. Prenez le téléchargement pour Intel.
chip_intel|es|Este Mac tiene un chip de Intel. Elige la descarga para Intel.
chip_intel|it|Questo Mac ha un chip Intel. Prendi il download per Intel.

docker_setup|en|Open the downloaded file and move Docker into Applications. Start Docker once and accept its terms.
docker_setup|de|Öffne die heruntergeladene Datei und zieh Docker in den Ordner Programme. Starte Docker einmal und stimme seinen Bedingungen zu.
docker_setup|fr|Ouvrez le fichier téléchargé et glissez Docker dans Applications. Lancez Docker une fois et acceptez ses conditions.
docker_setup|es|Abre el archivo descargado y arrastra Docker a Aplicaciones. Abre Docker una vez y acepta sus condiciones.
docker_setup|it|Apri il file scaricato e trascina Docker nella cartella Applicazioni. Avvia Docker una volta e accetta le sue condizioni.

docker_starting|en|Docker is installed but not running. Docker Desktop is starting. Please wait ...
docker_starting|de|Docker ist installiert, läuft aber nicht. Docker Desktop startet. Bitte warte ...
docker_starting|fr|Docker est installé, mais il n'est pas démarré. Docker Desktop démarre. Veuillez patienter ...
docker_starting|es|Docker está instalado, pero no está en marcha. Docker Desktop se está iniciando. Espera, por favor ...
docker_starting|it|Docker è installato, ma non è in funzione. Docker Desktop si sta avviando. Aspetta ...

docker_not_started|en|Docker did not start. Open Docker Desktop and wait until it says it is running.
docker_not_started|de|Docker ist nicht gestartet. Öffne Docker Desktop und warte, bis es meldet, dass es läuft.
docker_not_started|fr|Docker n'a pas démarré. Ouvrez Docker Desktop et attendez qu'il indique qu'il est en marche.
docker_not_started|es|Docker no se ha iniciado. Abre Docker Desktop y espera hasta que indique que está en marcha.
docker_not_started|it|Docker non è partito. Apri Docker Desktop e aspetta finché non dice che è in funzione.

compose_missing|en|Docker Compose is missing. It is a part of Docker Desktop. Update Docker Desktop.
compose_missing|de|Docker Compose fehlt. Es ist ein Teil von Docker Desktop. Aktualisiere Docker Desktop.
compose_missing|fr|Il manque Docker Compose. C'est une partie de Docker Desktop. Mettez Docker Desktop à jour.
compose_missing|es|Falta Docker Compose. Es una parte de Docker Desktop. Actualiza Docker Desktop.
compose_missing|it|Manca Docker Compose. È una parte di Docker Desktop. Aggiorna Docker Desktop.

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

not_for_chip|en|This version of Denmates has nothing for this Mac's chip ({chip}). It cannot be installed here.
not_for_chip|de|Diese Version von Denmates hat nichts für den Chip dieses Macs ({chip}). Sie lässt sich hier nicht installieren.
not_for_chip|fr|Cette version de Denmates n'a rien pour la puce de ce Mac ({chip}). Elle ne peut pas être installée ici.
not_for_chip|es|Esta versión de Denmates no tiene nada para el chip de este Mac ({chip}). No se puede instalar aquí.
not_for_chip|it|Questa versione di Denmates non ha niente per il chip di questo Mac ({chip}). Qui non si può installare.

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

disk_full|en|Docker has no room left on the disk for Denmates. Free some space on this Mac.
disk_full|de|Docker hat auf der Festplatte keinen Platz mehr für Denmates. Mach Platz auf diesem Mac.
disk_full|fr|Docker n'a plus de place sur le disque pour Denmates. Libérez de la place sur ce Mac.
disk_full|es|Docker ya no tiene sitio en el disco para Denmates. Libera espacio en este Mac.
disk_full|it|Docker non ha più spazio sul disco per Denmates. Libera un po' di spazio su questo Mac.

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

opener_starting|en|Docker Desktop is starting. Please wait ...
opener_starting|de|Docker Desktop startet. Bitte warte ...
opener_starting|fr|Docker Desktop démarre. Veuillez patienter ...
opener_starting|es|Docker Desktop se está iniciando. Espera, por favor ...
opener_starting|it|Docker Desktop si sta avviando. Aspetta ...

open_in_browser|en|Open {url} in your browser.
open_in_browser|de|Öffne {url} in deinem Browser.
open_in_browser|fr|Ouvrez {url} dans votre navigateur.
open_in_browser|es|Abre {url} en tu navegador.
open_in_browser|it|Apri {url} nel browser.

opener_done|en|You can close this window.
opener_done|de|Du kannst dieses Fenster schließen.
opener_done|fr|Vous pouvez fermer cette fenêtre.
opener_done|es|Puedes cerrar esta ventana.
opener_done|it|Puoi chiudere questa finestra.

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

zone_unknown|en|Time zone: UTC. The time zone of this Mac could not be read.
zone_unknown|de|Zeitzone: UTC. Die Zeitzone dieses Macs ließ sich nicht lesen.
zone_unknown|fr|Fuseau horaire : UTC. Le fuseau horaire de ce Mac n'a pas pu être lu.
zone_unknown|es|Zona horaria: UTC. No se pudo leer la zona horaria de este Mac.
zone_unknown|it|Fuso orario: UTC. Non riesco a leggere il fuso orario di questo Mac.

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

page_silent|en|Denmates is started, but its page does not answer yet. Open Terminal and type this line to see why:
page_silent|de|Denmates ist gestartet, aber seine Seite antwortet noch nicht. Öffne das Terminal und gib diese Zeile ein, dann siehst du den Grund:
page_silent|fr|Denmates a démarré, mais sa page ne répond pas encore. Ouvrez le Terminal et saisissez cette ligne pour voir pourquoi :
page_silent|es|Denmates se ha iniciado, pero su página aún no responde. Abre el Terminal y escribe esta línea para ver por qué:
page_silent|it|Denmates è avviato, ma la sua pagina non risponde ancora. Apri il Terminale e scrivi questa riga per vedere perché:

running|en|Denmates is running: {url}
running|de|Denmates läuft: {url}
running|fr|Denmates est en marche : {url}
running|es|Denmates está en marcha: {url}
running|it|Denmates è in funzione: {url}

desktop_file|en|A file "Denmates" is on your desktop. A double click on it opens Denmates.
desktop_file|de|Auf deinem Schreibtisch liegt eine Datei „Denmates“. Ein Doppelklick darauf öffnet Denmates.
desktop_file|fr|Un fichier « Denmates » se trouve sur votre bureau. Un double-clic dessus ouvre Denmates.
desktop_file|es|Hay un archivo «Denmates» en tu escritorio. Un doble clic en él abre Denmates.
desktop_file|it|Sulla scrivania c'è un file «Denmates». Un doppio clic lo apre.

desktop_file_none|en|To open Denmates later, double click this file: {file}
desktop_file_none|de|Um Denmates später zu öffnen, mach einen Doppelklick auf diese Datei: {file}
desktop_file_none|fr|Pour ouvrir Denmates plus tard, double-cliquez sur ce fichier : {file}
desktop_file_none|es|Para abrir Denmates más tarde, haz doble clic en este archivo: {file}
desktop_file_none|it|Per aprire Denmates più tardi, fai doppio clic su questo file: {file}

first_start|en|On the first start the box installs the AI programs. The page says when they are ready.
first_start|de|Beim ersten Start installiert die Box die KI-Programme. Die Seite sagt, wann sie bereit sind.
first_start|fr|Au premier démarrage, la boîte installe les programmes IA. La page indique quand ils sont prêts.
first_start|es|En el primer inicio, la caja instala los programas de IA. La página avisa cuando están listos.
first_start|it|Al primo avvio la scatola installa i programmi IA. La pagina dice quando sono pronti.

remove_how|en|To remove Denmates, double click uninstall-macos.command in the folder you unpacked.
remove_how|de|Zum Entfernen von Denmates mach einen Doppelklick auf uninstall-macos.command im entpackten Ordner.
remove_how|fr|Pour supprimer Denmates, double-cliquez sur uninstall-macos.command dans le dossier décompressé.
remove_how|es|Para quitar Denmates, haz doble clic en uninstall-macos.command en la carpeta descomprimida.
remove_how|it|Per togliere Denmates, fai doppio clic su uninstall-macos.command nella cartella estratta.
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

# until a language is chosen: the Mac's own. Its first language, as in "de-CH"; the shell's own setting is
# often empty on a Mac
MACLANG="$(defaults read -g AppleLanguages 2>/dev/null | sed -n 's/^[^a-zA-Z]*\([a-zA-Z][a-zA-Z]*\).*$/\1/p' | head -1)"
MACLANG="${MACLANG:-${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}}"
speak "$MACLANG"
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
docker_ok() { docker info >/dev/null 2>&1; }
docker_waits() {   # docker_waits SECONDS: true as soon as Docker answers; false when it has not answered after
  # that many seconds by the clock. One try can take many seconds, so tries alone are not counted. A try takes
  # two seconds at least: the count of tries beside the clock never ends the wait before the clock does.
  local i=0 end=$((SECONDS + $1))
  while [ "$SECONDS" -lt "$end" ] && [ "$i" -lt $(($1 / 2)) ]; do
    if docker_ok; then return 0; fi
    sleep 2; i=$((i + 1))
  done
  return 1
}
chip() {   # this Mac's chip, as the Mac itself tells it: arm64 (a chip from Apple) or amd64 (a chip from Intel).
  # "uname -m" is not asked: in a Terminal that runs under Rosetta it says x86_64 on a chip from Apple
  if [ "$(sysctl -n hw.optional.arm64 2>/dev/null)" = 1 ]; then echo arm64; else echo amd64; fi
}
# Docker Desktop, when it is missing: fetched from Docker's own server and installed by Docker's own installer,
# on the person's yes. Nothing of it lies in the archive of Denmates. Docker's terms are not accepted here: the
# person accepts them in Docker Desktop's own window, at its first start.
DD_TMP=""; DD_MOUNT=""   # the temporary folder of the fetch, and the place in it where Docker's file is opened
docker_tidy() {   # nothing of the fetch stays: Docker's file is closed again, and the temporary folder goes
  if [ -n "$DD_MOUNT" ]; then
    hdiutil detach "$DD_MOUNT" >/dev/null 2>&1 || hdiutil detach "$DD_MOUNT" -force >/dev/null 2>&1
    DD_MOUNT=""
  fi
  if [ -n "$DD_TMP" ]; then
    # the one file by its name, then the two folders only when they are empty: nothing else is deleted here
    rm -f "$DD_TMP/Docker.dmg"
    rmdir "$DD_TMP/volume" "$DD_TMP" 2>/dev/null
    DD_TMP=""
  fi
}
docker_install() {   # true when Docker's own installer ran and ended well. What it leaves, docker_tidy removes.
  local tmp="${TMPDIR:-/tmp}" signer
  DD_TMP="$(mktemp -d "${tmp%/}/denmates-docker.XXXXXX" 2>/dev/null)" || DD_TMP=""
  [ -n "$DD_TMP" ] || return 1
  t docker_fetching
  # from Docker's own server, the file for this Mac's chip; curl shows how far it is
  curl -fL --progress-bar -o "$DD_TMP/Docker.dmg" "https://desktop.docker.com/mac/main/$(chip)/Docker.dmg" || return 1
  # the file is opened at a place of this run's own, where the Finder does not show it, and for reading only.
  # Should hdiutil ever ask a question, it gets no answer and fails: nothing is answered for the person.
  # The place is noted before the file is opened: it is closed again also when the opening ends with an error.
  mkdir "$DD_TMP/volume" || return 1
  DD_MOUNT="$DD_TMP/volume"
  hdiutil attach -nobrowse -readonly -mountpoint "$DD_MOUNT" "$DD_TMP/Docker.dmg" </dev/null >/dev/null 2>&1 || return 1
  # macOS is asked whether the program in it is Docker's: it must accept the program, and the line "origin=" of
  # its answer, which names who signed it, must name Docker Inc
  signer="$(spctl -a -t exec -vv "$DD_MOUNT/Docker.app" 2>&1)" || return 1
  signer="$(sed -n 's/^origin=//p' <<< "$signer")"
  case "$signer" in *"Docker Inc"*) ;; *) return 1 ;; esac
  t docker_password
  # Docker's own installer. With --user it does now what needs the password, and Docker Desktop asks for it no
  # second time at its first start.
  sudo "$DD_MOUNT/Docker.app/Contents/MacOS/install" --user="${USER:-$(id -un)}" || return 1
}
zone() {   # this Mac's time zone as a name like Europe/Berlin; nothing when it cannot be read
  local z
  z="$(readlink /etc/localtime 2>/dev/null | sed -n 's|^.*/zoneinfo/||p')"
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
same_file() { [ -f "$1" ] && [ -f "$2" ] && [ "$(checksum "$1")" = "$(checksum "$2")" ]; }   # both are there and hold the same
in_image() { sed -n "s/^$1=//p" "$HERE/IMAGE" | tr -d '\r' | head -1; }   # a value from the file IMAGE
kind() {   # this Mac's kind: amd64 (a chip from Intel) or arm64 (a chip from Apple). Docker is asked, because
  # Docker runs the box; when it does not say, the Mac itself is asked
  case "$(docker info --format '{{.Architecture}}' 2>/dev/null)" in
    x86_64|amd64)  echo amd64; return ;;
    aarch64|arm64) echo arm64; return ;;
  esac
  chip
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
  # and den-box:dev, which an installer before 0.2.0 built on this Mac
  local repo="${IMAGE%:*}"
  { docker image ls --format '{{.Repository}}:{{.Tag}}' den-box 2>/dev/null
    if [ "$repo" != den-box ]; then docker image ls --format '{{.Repository}}:{{.Tag}}' "$repo" 2>/dev/null; fi
  } | sort -u
}

# The unpacked folder must be whole. These files lie beside this one in the archive, and all of them go into the
# program folder. The box itself is not among them: it is the image, which Docker keeps.
OURS="compose.yml compose.mac.yml VERSION IMAGE README.txt LICENSE THIRD_PARTY.md uninstall-macos.command install-macos.command"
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
FRESH=0   # 1 when this run installed Docker Desktop
if ! command -v docker >/dev/null 2>&1; then
  t docker_missing
  t docker_terms
  t docker_free
  t docker_paid
  # --yes is a yes to this question. Without it and without a keyboard nobody said yes.
  if [ "$YES" = 1 ]; then REPLY=y; elif [ "$TTY" = 1 ]; then ask "$(t docker_install_ask)" "$(t yes_letter)"; else REPLY=n; fi
  if is_yes "$REPLY"; then
    # however this ends, also when the window is closed in the middle: nothing of the fetch stays
    trap docker_tidy EXIT; trap 'exit 130' INT TERM HUP
    if docker_install; then FRESH=1; fi
    docker_tidy
    trap - EXIT INT TERM HUP
    if [ "$FRESH" = 0 ]; then t docker_auto_failed; fi
  fi
  if [ "$FRESH" = 0 ]; then   # a no, or a step that failed: Docker's page, and the person installs it
    t docker_get
    if [ "$(chip)" = arm64 ]; then t chip_apple; else t chip_intel; fi
    t docker_setup
    t docker_no_account
    t again
    if [ "$TTY" = 1 ] && [ "$OPEN" = 1 ]; then open "https://www.docker.com/products/docker-desktop/" >/dev/null 2>&1; fi
    bye 1
  fi
fi
# Docker Desktop's own windows may ask the person to sign in or to make an account at Docker. Denmates needs
# none. So wherever this run starts Docker Desktop or tells the person to open it, it says so (docker_no_account),
# once in a run: not again where the wait that follows ends without Docker.
if [ "$FRESH" = 1 ]; then
  # Docker Desktop is started by its place: by its name a Mac may not know yet a program that came a moment ago.
  # At its first start it shows Docker's terms, and Docker answers only after the person has accepted them: ten
  # minutes at most. Then this run goes on with its next step.
  if ! open -a /Applications/Docker.app >/dev/null 2>&1 && ! open -a Docker >/dev/null 2>&1; then
    t docker_not_started
    t docker_no_account
    t again
    bye 1
  fi
  t docker_opens
  t docker_no_account
  if ! docker_waits 600; then
    t docker_not_ready
    t again
    bye 1
  fi
elif ! docker_ok; then
  if open -a Docker >/dev/null 2>&1; then   # false when the Mac finds no Docker Desktop to start
    t docker_starting
    t docker_no_account
    i=0; while [ "$i" -lt 90 ] && ! docker_ok; do sleep 2; i=$((i + 1)); done
    if ! docker_ok; then
      t docker_not_started
      t again
      bye 1
    fi
  else
    t docker_not_started
    t docker_no_account
    t again
    bye 1
  fi
fi
if ! docker compose version >/dev/null 2>&1; then
  t compose_missing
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
  case "$MACLANG" in
    de*) d=Deutsch ;; fr*) d=Français ;; es*) d=Español ;; it*) d=Italiano ;; nl*) d=Nederlands ;; *) d=English ;;
  esac
  if [ -n "$OLDLANG" ]; then d="$OLDLANG"; fi   # who starts anew is asked again, and Enter keeps the language
  ask "$(t language_ask) (Deutsch, Français, Italiano, English, Español, ...)" "$d"
  LANGUAGE="$REPLY"
fi
LANGUAGE="$(lang_name "$LANGUAGE")"   # "de" or "German" becomes Deutsch: the page knows the five by these names
speak "$LANGUAGE"                     # from here on in the chosen language
t language_is language "$LANGUAGE"

# ---- the image: the box, built once and shipped. Nothing is built on this Mac.
say "$(t step_image)"
# An update: another version is installed here. The person reads first, and again at the end, that what is theirs stays.
UPDATE=0
if [ "$NEW" = 1 ]; then
  t starts_anew
elif [ -f "$OLDENV" ] && [ "$(head -1 "$APPDIR/VERSION" 2>/dev/null | tr -d '[:space:]')" != "$VERSION" ]; then
  UPDATE=1
  t update_keeps
fi
# Which image: the one for this Mac's kind. A Mac with a chip from Apple takes the image for Intel when this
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
# worked, nothing on this Mac is changed.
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

# The same version again: when its box runs from this image, its page answers and its file on the desktop is
# there, nothing is changed. Without that file the run goes on as an install: a run that ended before its last
# step never made it.
if [ "$TOOK" = 0 ] && [ "$ASKED" = 0 ] && [ "$NEW" = 0 ] && [ -f "$OLDENV" ] && [ -f "$APPDIR/compose.yml" ] && [ -f "$HOME/Desktop/Denmates.command" ] \
   && [ "$(head -1 "$APPDIR/VERSION" 2>/dev/null | tr -d '[:space:]')" = "$VERSION" ]; then
  OLDPORT="$(sed -n 's/^DEN_PORT=//p' "$OLDENV")"
  if [ -n "$OLDPORT" ] && [ "$(docker inspect --format '{{.State.Running}} {{.Config.Image}}' den-box 2>/dev/null)" = "true $IMAGE" ] \
     && page_answers "$OLDPORT"; then
    t up_to_date version "$VERSION" url "http://localhost:$OLDPORT"
    if [ "$OPEN" = 1 ]; then open "http://localhost:$OLDPORT" >/dev/null 2>&1 || true; fi
    bye 0
  fi
fi

say "$(t step_place)"
# the Mates' folder: the one of an earlier install, else ~/DENMATES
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
fi
mkdir -p "$FOLDER" "$APPDIR"
# A program folder from before 0.2.0 holds a folder "image", from which that installer built the box. A Mac's
# disk does not tell capitals apart: that folder and the file IMAGE are one name on it. So the folder goes
# before anything is kept or copied. The version before does not need it to start again.
if [ "$HERE" != "$APPDIR" ] && [ -d "$APPDIR/image" ]; then rm -rf "${APPDIR:?}/image"; fi
# An update: a box of another version is installed. What it needs to start again is kept in the folder
# "before" until the new page answers: its files, and the two files that this run writes anew (.env and the
# file that opens the page). The volume and the Mates' folder are not touched by an update.
BEFORE=""; KEPT="$OURS .env den-open.command"
WAS="$(docker inspect --format '{{.Config.Image}}' den-box 2>/dev/null | head -1)"
if [ "$HERE" != "$APPDIR" ] && [ -f "$APPDIR/compose.yml" ] && [ -n "$WAS" ] && [ "$WAS" != "$IMAGE" ]; then
  BEFORE="$APPDIR/before"
  rm -rf "$BEFORE"; mkdir -p "$BEFORE"
  for f in $KEPT; do
    if [ -f "$APPDIR/$f" ]; then cp -p "$APPDIR/$f" "$BEFORE/$f"; fi
  done
fi
if [ "$HERE" != "$APPDIR" ]; then
  # What the box needs on a Mac beside compose.yml: Docker reads a compose.override.yml with it. One of your own
  # stays, also one that began as ours: ours is only the one that is still as an installer laid it.
  if same_file "$APPDIR/compose.override.yml" "$APPDIR/compose.mac.yml"; then rm -f "$APPDIR/compose.override.yml"; fi
  for f in $OURS; do cp "$HERE/$f" "$APPDIR/$f"; done
fi
if [ ! -f "$APPDIR/compose.override.yml" ]; then
  cp "$APPDIR/compose.mac.yml" "$APPDIR/compose.override.yml"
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
# the time zone of this Mac, so that a day in Denmates turns at your midnight; when it cannot be read,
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
# the three sentences the file below says, in the chosen language and written so that the shell reads them back
# as they are
WAIT_SAYS="$(printf '%q' "$(t opener_starting)")"
OPEN_SAYS="$(printf '%q' "$(t open_in_browser url "$URL")")"
DONE_SAYS="$(printf '%q' "$(t opener_done)")"
# The file waits for the page as this installer does: until it answers over HTTP, 120 seconds at most. For that
# it gets the two functions above as they stand here (declare -f writes them out).
{ cat <<'OPENER'
#!/bin/bash
# Start Denmates if it is not running, wait until its page answers, then open the page.
OPENER
  declare -f page_answers waits
  cat <<OPENER
PATH="\$PATH:/usr/local/bin:/opt/homebrew/bin:\$HOME/.docker/bin:/Applications/Docker.app/Contents/Resources/bin"
if ! docker info >/dev/null 2>&1 && open -a Docker >/dev/null 2>&1; then
  echo $WAIT_SAYS
  i=0; while [ "\$i" -lt 90 ] && ! docker info >/dev/null 2>&1; do sleep 2; i=\$((i + 1)); done
fi
cd "$APPDIR" && docker compose -p den-box up -d >/dev/null 2>&1
waits $PORT 120
open "$URL" || echo $OPEN_SAYS
echo $DONE_SAYS
OPENER
} > "$APPDIR/den-open.command"
chmod +x "$APPDIR/den-open.command" "$APPDIR/install-macos.command" "$APPDIR/uninstall-macos.command" 2>/dev/null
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
  # the compose.override.yml, when it is ours, is the one of the version before again too: 0.4.1 and older have none
  OURS_TOO=0
  if same_file "$APPDIR/compose.override.yml" "$APPDIR/compose.mac.yml"; then OURS_TOO=1; rm -f "$APPDIR/compose.override.yml"; fi
  for f in $KEPT; do
    if [ -f "$BEFORE/$f" ]; then cp -p "$BEFORE/$f" "$APPDIR/$f"; else rm -f "$APPDIR/$f"; fi
  done
  if [ "$OURS_TOO" = 1 ] && [ -f "$APPDIR/compose.mac.yml" ]; then cp "$APPDIR/compose.mac.yml" "$APPDIR/compose.override.yml"; fi
  rm -rf "$BEFORE"
  # .env is the one of the version before again: that version answers on the port that .env names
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
# copied here to build the box, and every other image of the box. The folder "image" is not in this list: it
# went before the copy, and on a Mac's disk its name is the name of the file IMAGE, which stays.
rm -rf "${APPDIR:?}/before" "$APPDIR/update-failed.txt" "$APPDIR/Dockerfile" "$APPDIR/.dockerignore"
for d in server template beasts bin design; do rm -rf "${APPDIR:?}/$d"; done
{ box_images; echo "$WAS"; } | sort -u | while read -r old; do   # $WAS: the image the box ran from before
  if [ -n "$old" ] && [ "$old" != "$IMAGE" ]; then docker image rm "$old" >/dev/null 2>&1; fi
done
echo
t running url "$URL"
# the file on the desktop is made here and did not come from the internet: a Mac opens it without a warning
if cp "$APPDIR/den-open.command" "$HOME/Desktop/Denmates.command" 2>/dev/null && chmod +x "$HOME/Desktop/Denmates.command"; then
  t desktop_file
else
  t desktop_file_none file "$APPDIR/den-open.command"
fi
if [ "$UPDATE" = 1 ]; then t update_done version "$VERSION"; else t first_start; fi
t remove_how
if [ "$OPEN" = 1 ]; then open "$URL" >/dev/null 2>&1 || true; fi
bye 0
