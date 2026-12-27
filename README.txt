DENMATES

Deutsch:   gleich hier unten.
Français : plus bas, sous « FRANÇAIS ».
Italiano:  più in basso, sotto «ITALIANO».
English:   further down, under "ENGLISH".
Español:   más abajo, en «ESPAÑOL».


======================================================================
DEUTSCH
======================================================================

In Denmates wohnen KI-Helfer auf deinem eigenen Computer, die Mates.
Du schreibst ihnen im Browser, und was ein Mate weiß und macht, liegt
als Dateien in einem Ordner bei dir.

Denmates braucht Docker. In diesem Programm läuft Denmates. Der
Installer sieht nach, ob Docker da ist. Fehlt es, fragt er dich.
Sagst du Ja, holt er unter Windows und macOS Docker Desktop von
Docker und installiert es. Unter Linux installiert er dann Docker
mit Dockers eigenem Skript. Sonst zeigt er dir, wo du Docker
bekommst.

Unter Windows braucht Docker WSL, einen Teil von Windows, der von
Microsoft kommt. Fehlt es, fragt dich der Installer. Sagst du Ja,
installiert er es. Starte danach Windows neu und dann den Installer
noch einmal.

Docker Desktop ist ein Programm von Docker und steht unter Dockers
Bedingungen. Du stimmst ihnen in seinem eigenen Fenster zu. Es ist
kostenlos für den privaten Gebrauch und für Firmen mit weniger als
250 Beschäftigten und weniger als 10 Millionen US-Dollar
Jahresumsatz. Größere Firmen und staatliche Stellen brauchen ein
kostenpflichtiges Abo von Docker:
https://docs.docker.com/subscription/desktop-license/

Fragt Docker Desktop nach einer Anmeldung oder einem Konto,
überspringe das. Denmates braucht kein Konto bei Docker.

INSTALLIEREN

Denmates kommt als eine Datei oder als zwei.
  Eine Datei: Entpacke sie. Du bekommst den Ordner „den“.
  Zwei Dateien: Lege beide in denselben Ordner, zum Beispiel in
  „Downloads“. Entpacke nur die kleinere. Du bekommst den Ordner
  „den“. Die größere beginnt mit „den-box“ und bleibt, wie sie ist.
  Der Installer findet sie.

Windows
  1. Rechtsklick auf die Zip-Datei, dann „Alle extrahieren“.
  2. Öffne den neuen Ordner „den“. Doppelklick auf
     install-windows.bat.
  3. Zeigt Windows ein blaues Fenster „Der Computer wurde durch
     Windows geschützt“? Klicke dort auf „Weitere Informationen“,
     dann auf „Trotzdem ausführen“.

macOS
  1. Öffne den Ordner „den“. Doppelklick auf install-macos.command.
  2. Öffnet macOS die Datei nicht? Lege sie nicht in den Papierkorb,
     wenn macOS das anbietet. Öffne die Systemeinstellungen, dann
     „Datenschutz & Sicherheit“. Weiter unten steht eine Zeile zu
     install-macos.command. Klicke dort auf „Dennoch öffnen“.

Linux
  1. Öffne den Ordner „den“ in einem Terminal.
  2. Tippe:  bash install-linux.sh

Der Installer fragt nach deiner Sprache. Dann lädt er Denmates in
Docker, startet es und öffnet die Seite. Das dauert ein paar Minuten.
Beim ersten Start holt Denmates die KI-Programme aus dem Internet. Die
Seite sagt, wann sie bereit sind.

DIE SEITE ÖFFNEN

Denmates ist eine Seite in deinem Browser.
  Windows: Doppelklick auf „Denmates“ auf dem Desktop.
  macOS:   Doppelklick auf „Denmates“ auf dem Schreibtisch.
  Linux:   Klick auf das Denmates-Symbol bei deinen Programmen.
Oder tippe die Adresse in den Browser. Der Installer nennt sie an
seinem Ende. Meist ist es http://localhost:7300

AUF HANDY UND TABLET

Ohne Tailscale öffnest du die Seite nur auf deinem Computer. Mit
Tailscale öffnest du sie auch auf dem Handy und dem Tablet, am
Küchentisch und im Zug. Tailscale legt eine private Leitung zwischen
deinen Geräten. Wie das geht, steht auf der Seite unter „Netzwerk“.

FÜR DIE GANZE FAMILIE

Jeder bekommt einen eigenen Eingang mit einer PIN und eigene Mates.
Du wählst, worauf sie laufen und was sie dürfen. Und du kannst
mitlesen. Du richtest es auf der Seite unter „Einstellungen“ ein, bei
„Für die Familie“.

DER ORDNER DEINER MATES

Deine Mates wohnen im Ordner DENMATES. Er liegt in deinem persönlichen
Ordner, neben „Dokumente“ und „Downloads“. Jeder Mate hat dort einen
eigenen Ordner. Die Dateien gehören dir: Du kannst sie öffnen und
kopieren.

Einen Mate, den du nicht mehr brauchst, schickst du auf der Seite in
den Ruhestand. Sein Ordner liegt dann in DENMATES im Ordner
„_archive“, und auf der Seite holst du ihn zurück.

Skills und Wissen, die alle Mates teilen, liegen in DENMATES im Ordner
„_shared“. Wie ein Mate Neues lernt, erklärt die Hilfe auf der Seite.

AKTUALISIEREN

Auf der Seite, unter Einstellungen, „Version“: Dort siehst du, ob es
eine neue Version gibt, und holst sie mit einem Klick. Alles bleibt.

Von Hand: Lösche zuerst den alten Ordner „den“ bei deinen Downloads. Lade die
neue Version herunter, entpacke sie und starte den Installer noch
einmal. Er fragt, ob du behalten willst, was da ist, oder neu
anfängst.
  Behalten: Deine Mates, deine Anmeldungen und deine Einstellungen
  bleiben. Startet die neue Version nicht, läuft wieder die Version
  davor. Der Installer sagt es dir.
  Neu anfangen: Denmates ist dann wie am ersten Tag. Der alte Ordner
  DENMATES bleibt auf deinem Computer, mit dem Datum im Namen.

ENTFERNEN

  Windows: Doppelklick auf uninstall-windows.bat.
  macOS:   Doppelklick auf uninstall-macos.command. Öffnet macOS die
           Datei nicht, öffne sie so wie den Installer.
  Linux:   Tippe im Terminal im Ordner „den“:  bash uninstall-linux.sh
Der Ordner DENMATES bleibt. Am Ende steht, was sonst noch auf deinem
Computer bleibt.

LIZENZ

Denmates ist Open Source und steht unter der AGPL, Version 3 oder
neuer. Es kommt ohne Gewähr. Der Text steht in der Datei LICENSE. Die
Teile anderer stehen in THIRD_PARTY.md. Was deine Mates für dich
schreiben, gehört dir.


======================================================================
FRANÇAIS
======================================================================

Dans Denmates, des assistants IA vivent sur votre propre ordinateur :
les Mates. Vous leur écrivez dans votre navigateur, et ce qu'un Mate
sait et produit se trouve chez vous, en fichiers, dans un dossier.

Denmates a besoin de Docker, le programme dans lequel il tourne.
L'installateur vérifie si Docker est là. S'il manque, l'installateur
vous pose la question. Si vous dites oui, sous Windows et macOS, il
télécharge Docker Desktop chez Docker et l'installe. Sous Linux, il
installe alors Docker avec le script de Docker. Sinon, il vous
montre où trouver Docker.

Sous Windows, Docker a besoin de WSL, un composant de Windows fait par
Microsoft. S'il manque, l'installateur vous pose la question. Si vous
dites oui, il l'installe. Redémarrez ensuite Windows et relancez
l'installateur.

Docker Desktop est le programme de Docker, soumis aux conditions de
Docker. Vous les acceptez dans sa propre fenêtre. Il est gratuit
pour un usage personnel et pour les entreprises de moins de 250
employés et de moins de 10 millions de dollars américains de chiffre
d'affaires annuel. Les entreprises plus grandes et les
administrations publiques ont besoin d'un abonnement payant de
Docker : https://docs.docker.com/subscription/desktop-license/

Si Docker Desktop vous demande de vous connecter ou de créer un
compte, passez cette étape. Denmates n'a pas besoin de compte Docker.

INSTALLER

Denmates arrive en un fichier ou en deux.
  Un fichier : décompressez-le. Vous obtenez le dossier « den ».
  Deux fichiers : placez les deux dans le même dossier, par exemple
  Téléchargements. Décompressez seulement le plus petit. Vous obtenez
  le dossier « den ». Le plus gros commence par « den-box » et reste
  tel quel. L'installateur le trouve.

Windows
  1. Clic droit sur le fichier zip, puis « Extraire tout ».
  2. Ouvrez le nouveau dossier « den ». Double-cliquez sur
     install-windows.bat.
  3. Windows affiche une fenêtre bleue « Windows a protégé votre
     ordinateur » ? Cliquez sur « Informations complémentaires »,
     puis sur « Exécuter quand même ».

macOS
  1. Ouvrez le dossier « den ». Double-cliquez sur
     install-macos.command.
  2. macOS n'ouvre pas le fichier ? Ne le mettez pas à la corbeille
     si macOS le propose. Ouvrez Réglages Système, puis
     « Confidentialité et sécurité ». Plus bas se trouve une ligne sur
     install-macos.command. Cliquez sur « Ouvrir quand même ».

Linux
  1. Ouvrez le dossier « den » dans un terminal.
  2. Tapez :  bash install-linux.sh

L'installateur demande votre langue. Puis il charge Denmates dans
Docker, le démarre et ouvre sa page. Cela prend quelques minutes.
Au premier démarrage, Denmates va chercher les programmes d'IA sur
Internet. La page dit quand ils sont prêts.

OUVRIR LA PAGE

Denmates est une page dans votre navigateur.
  Windows : double-cliquez sur « Denmates » sur le Bureau.
  macOS :   double-cliquez sur « Denmates » sur le Bureau.
  Linux :   cliquez sur l'icône Denmates parmi vos applications.
Ou tapez l'adresse dans votre navigateur. L'installateur la donne à
la fin. Le plus souvent, c'est http://localhost:7300

SUR VOTRE TÉLÉPHONE ET VOTRE TABLETTE

Sans Tailscale, la page ne s'ouvre que sur votre ordinateur. Avec
Tailscale, vous l'ouvrez aussi sur votre téléphone et votre tablette,
à la table de la cuisine et dans le train. Tailscale tire une ligne
privée entre vos appareils. Sur la page, « Réseau » montre comment
faire.

POUR TOUTE LA FAMILLE

Chacun a sa propre entrée avec un code PIN et ses propres Mates. Vous
choisissez sur quoi ils tournent et ce qu'ils peuvent faire. Et vous
pouvez lire les conversations. Cela se prépare sur la page, sous
« Réglages », à « Pour la famille ».

LE DOSSIER DE VOS MATES

Vos Mates vivent dans le dossier DENMATES. Il se trouve dans votre
dossier personnel, à côté de Documents et de Téléchargements. Chaque
Mate y a son propre dossier. Les fichiers sont à vous : vous pouvez
les ouvrir et les copier.

Un Mate dont vous n'avez plus besoin, vous le mettez à la retraite sur
la page. Son dossier se trouve alors dans DENMATES, dans le dossier «
_archive », et vous le faites revenir sur la page.

Les compétences et les connaissances que tous les Mates partagent se
trouvent dans DENMATES, dans le dossier « _shared ». L'aide de la page
explique comment un Mate apprend.

METTRE À JOUR

Sur la page, sous Réglages, « Version » : vous y voyez s'il y a une
nouvelle version, et un clic suffit. Tout reste.

À la main : supprimez d'abord l'ancien dossier « den » dans vos téléchargements.
Téléchargez la nouvelle version, décompressez-la et relancez
l'installateur. Il demande si vous voulez garder ce qui est là ou
recommencer.
  Garder : vos Mates, vos connexions et vos réglages restent. Si la
  nouvelle version ne démarre pas, la version précédente tourne de
  nouveau. L'installateur vous le dit.
  Recommencer : Denmates est alors comme au premier jour. L'ancien
  dossier DENMATES reste sur votre ordinateur, avec la date dans son
  nom.

SUPPRIMER

  Windows : double-cliquez sur uninstall-windows.bat.
  macOS :   double-cliquez sur uninstall-macos.command. Si macOS ne
            l'ouvre pas, ouvrez-le comme l'installateur.
  Linux :   dans un terminal, dans le dossier « den », tapez :
            bash uninstall-linux.sh
Le dossier DENMATES reste. À la fin, le désinstallateur dit ce qui
reste encore sur votre ordinateur.

LICENCE

Denmates est open source, sous licence AGPL, version 3 ou ultérieure.
Il est fourni sans garantie. Le texte se trouve dans le fichier
LICENSE. Les parties faites par d'autres sont nommées dans
THIRD_PARTY.md. Ce que vos Mates écrivent pour vous est à vous.


======================================================================
ITALIANO
======================================================================

In Denmates vivono aiutanti IA sul tuo computer: i Mates. Scrivi loro
dal browser, e quello che un Mate sa e fa resta da te, in file, dentro
una cartella.

Denmates ha bisogno di Docker, il programma in cui gira. Il programma
di installazione controlla se Docker c'è. Se manca, ti chiede se
installarlo. Se dici di sì, su Windows e macOS scarica Docker Desktop
da Docker e lo installa. Su Linux installa Docker con lo script di
Docker. Se dici di no, ti mostra dove trovare Docker.

Su Windows, Docker ha bisogno di WSL, una parte di Windows fatta da
Microsoft. Se manca, il programma di installazione ti chiede se
installarla. Se dici di sì, la installa. Poi riavvia Windows e avvia
di nuovo il programma di installazione.

Docker Desktop è un programma di Docker. Valgono le condizioni di
Docker: le accetti nella sua finestra. È gratuito per uso personale e
per le aziende con meno di 250 dipendenti e meno di 10 milioni di
dollari USA di fatturato annuo. Alle aziende più grandi e agli enti
pubblici serve un abbonamento a pagamento di Docker:
https://docs.docker.com/subscription/desktop-license/

Se Docker Desktop ti chiede di accedere o di creare un account, salta
quel passo. Denmates non ha bisogno di un account Docker.

INSTALLARE

Denmates arriva in un file o in due.
  Un file: estrailo. Ottieni la cartella «den».
  Due file: mettili tutti e due nella stessa cartella, per esempio in
  Download. Estrai solo il più piccolo. Ottieni la cartella «den». Il
  più grande comincia con «den-box» e resta com'è. Il programma di
  installazione lo trova.

Windows
  1. Clic destro sul file zip, poi «Estrai tutto».
  2. Apri la nuova cartella «den». Doppio clic su
     install-windows.bat.
  3. Windows mostra una finestra blu e non avvia il file? Fai clic su
     «Ulteriori informazioni», poi su «Esegui comunque».

macOS
  1. Apri la cartella «den». Doppio clic su install-macos.command.
  2. macOS non apre il file? Non spostarlo nel Cestino, se macOS te lo
     propone. Apri Impostazioni di Sistema, poi «Privacy e sicurezza».
     Più in basso c'è una riga su install-macos.command. Fai clic su
     «Apri comunque».

Linux
  1. Apri la cartella «den» in un terminale.
  2. Scrivi:  bash install-linux.sh

Il programma di installazione ti chiede la lingua. Poi carica Denmates
in Docker, lo avvia e apre la sua pagina. Ci vuole qualche minuto.
Al primo avvio Denmates prende i programmi IA da internet. La pagina
dice quando sono pronti.

APRIRE LA PAGINA

Denmates è una pagina nel tuo browser.
  Windows: doppio clic su «Denmates» sul desktop.
  macOS:   doppio clic su «Denmates» sulla scrivania.
  Linux:   clic sull'icona di Denmates tra le tue applicazioni.
Oppure scrivi l'indirizzo nel browser. Il programma di installazione
lo dice alla fine. Quasi sempre è http://localhost:7300

SUL TELEFONO E SUL TABLET

Senza Tailscale la pagina si apre solo sul tuo computer. Con Tailscale
la apri anche sul telefono e sul tablet, al tavolo della cucina e in
treno. Tailscale crea un collegamento privato tra i tuoi dispositivi.
Come si fa, lo vedi nella pagina, in «Rete».

PER TUTTA LA FAMIGLIA

Ognuno ha la sua entrata con un PIN, e i suoi Mates. Tu scegli su che
cosa girano e che cosa possono fare. E puoi leggere le conversazioni.
Si prepara sulla pagina, in «Impostazioni», a «Per la famiglia».

LA CARTELLA DEI TUOI MATES

I tuoi Mates vivono nella cartella DENMATES. È nella tua cartella
personale, accanto a Documenti e Download. Lì ogni Mate ha la sua
cartella. I file sono tuoi: puoi aprirli e copiarli.

Un Mate che non ti serve più lo mandi in pensione dalla pagina. La sua
cartella finisce allora in DENMATES, nella cartella «_archive», e
dalla pagina lo fai tornare.

Le abilità e le conoscenze che tutti i Mates condividono sono in
DENMATES, nella cartella «_shared». L'aiuto nella pagina spiega come
impara un Mate.

AGGIORNARE

Nella pagina, in Impostazioni, «Versione»: lì vedi se c'è una nuova
versione, e basta un clic. Tutto resta.

A mano: prima elimina la vecchia cartella «den» tra i tuoi download. Scarica
la nuova versione, estraila e avvia di nuovo il programma di
installazione. Ti chiede se vuoi tenere quello che c'è o
ricominciare.
  Tenere: i tuoi Mates, i tuoi accessi e le tue impostazioni restano.
  Se la nuova versione non parte, torna in funzione quella di prima.
  Il programma di installazione te lo dice.
  Ricominciare: Denmates è come il primo giorno. La vecchia cartella
  DENMATES resta sul tuo computer, con la data nel nome.

TOGLIERE DENMATES

  Windows: doppio clic su uninstall-windows.bat.
  macOS:   doppio clic su uninstall-macos.command. Se macOS non lo
           apre, aprilo come il programma di installazione.
  Linux:   in un terminale, nella cartella «den», scrivi:
           bash uninstall-linux.sh
La cartella DENMATES resta. Alla fine il programma dice che cos'altro
resta sul tuo computer.

LICENZA

Denmates è open source, con licenza AGPL, versione 3 o successiva.
Viene fornito senza garanzia. Il testo è nel file LICENSE. Le parti
fatte da altri sono elencate in THIRD_PARTY.md. Quello che i tuoi
Mates scrivono per te è tuo.


======================================================================
ENGLISH
======================================================================

In Denmates, AI helpers called Mates live on your own computer. You
write to them in your browser, and what a Mate knows and makes lies as
files in a folder of yours.

Denmates needs Docker, the program it runs in. The installer checks
whether Docker is there. If it is missing, the installer asks you.
If you say yes, on Windows and macOS it fetches Docker Desktop from
Docker and installs it. On Linux it then installs Docker with
Docker's own script. Otherwise it shows you where to get Docker.

On Windows, Docker needs WSL, a part of Windows made by Microsoft. If
it is missing, the installer asks you. If you say yes, it installs
WSL. Then restart Windows and start the installer once more.

Docker Desktop is Docker's program, under Docker's terms. You accept
them in its own window. It is free for personal use and for
companies with fewer than 250 employees and less than 10 million US
dollars in annual revenue. Larger companies and government bodies
need a paid plan from Docker:
https://docs.docker.com/subscription/desktop-license/

If Docker Desktop asks you to sign in or sign up, skip that. Denmates
needs no Docker account.

INSTALL

Denmates comes as one file or as two.
  One file: unpack it. You get a folder named "den".
  Two files: put both into the same folder, for example Downloads.
  Unpack only the smaller one. You get a folder named "den". The
  larger one begins with "den-box" and stays as it is. The installer
  finds it.

Windows
  1. Right-click the zip file and choose "Extract All".
  2. Open the new folder "den". Double click install-windows.bat.
  3. Windows shows a blue window "Windows protected your PC"? Click
     "More info" there, then "Run anyway".

macOS
  1. Open the folder "den". Double click install-macos.command.
  2. macOS does not open the file? Do not move it to the Trash when
     macOS offers that. Open System Settings, then "Privacy &
     Security". Further down is a line about install-macos.command.
     Click "Open Anyway" there.

Linux
  1. Open the folder "den" in a terminal.
  2. Type:  bash install-linux.sh

The installer asks for your language. Then it loads Denmates into
Docker, starts it and opens its page. This takes a few minutes.
At the first start Denmates fetches the AI programs from the internet.
The page says when they are ready.

OPEN THE PAGE

Denmates is a page in your browser.
  Windows: double click "Denmates" on the desktop.
  macOS:   double click "Denmates" on the desktop.
  Linux:   click the Denmates icon among your applications.
Or type the address into your browser. The installer names it at its
end. Mostly it is http://localhost:7300

ON YOUR PHONE AND TABLET

Without Tailscale, you can open the page only on your computer. With
Tailscale, you can also open it on your phone and your tablet, at the
kitchen table and on the train. Tailscale runs a private line between
your devices. "Network" on the page shows you how.

FOR THE WHOLE FAMILY

Everybody gets an entrance of their own with a PIN, and Mates of their
own. You choose what they run on and what they may do. And you can
read along. You set it up on the page under "Settings", at "For the
family".

YOUR MATES' FOLDER

Your Mates live in the folder DENMATES. It is in your home folder,
beside Documents and Downloads. Each Mate has a folder of its own
there. The files are yours: you can open and copy them.

A Mate you no longer need you retire on the page. Its folder then lies
in DENMATES in the folder "_archive", and on the page you bring it
back.

Skills and knowledge that all Mates share lie in DENMATES in the
folder "_shared". How a Mate learns something new is explained in the
help on the page.

UPDATE

On the page, under Settings, "Version": there you see whether there is
a new version, and one click brings it. Everything stays.

By hand: first delete the old folder "den" among your downloads. Download the
new version, unpack it and start the installer again. It asks whether
you want to keep what is there or start anew.
  Keep: your Mates, your sign-ins and your settings stay. If the new
  version does not start, the version before runs again. The installer
  tells you so.
  Start anew: Denmates is then as on its first day. The old folder
  DENMATES stays on your computer, with the date in its name.

REMOVE

  Windows: double click uninstall-windows.bat.
  macOS:   double click uninstall-macos.command. If macOS does not
           open it, open it the same way as the installer.
  Linux:   in a terminal in the folder "den", type:
           bash uninstall-linux.sh
The folder DENMATES stays. At its end the uninstaller says what else
stays on your computer.

LICENCE

Denmates is open source, under the AGPL, version 3 or later. It comes
without warranty. The text is in the file LICENSE. The parts made by
others are named in THIRD_PARTY.md. What your Mates write for you is
yours.


======================================================================
ESPAÑOL
======================================================================

En Denmates viven ayudantes de IA en tu propio ordenador: los Mates.
Les escribes en tu navegador, y lo que un Mate sabe y hace queda
contigo, en archivos, dentro de una carpeta.

Denmates necesita Docker, el programa en el que funciona. El
instalador comprueba si Docker está. Si falta, el instalador te
pregunta. Si dices que sí, en Windows y macOS descarga Docker
Desktop de Docker y lo instala. En Linux instala entonces Docker con
el script de Docker. Si no, te muestra dónde conseguir Docker.

En Windows, Docker necesita WSL, una parte de Windows hecha por
Microsoft. Si falta, el instalador te pregunta. Si dices que sí, la
instala. Después reinicia Windows e inicia otra vez el instalador.

Docker Desktop es el programa de Docker y está sujeto a las
condiciones de Docker. Las aceptas en su propia ventana. Es gratuito
para uso personal y para empresas con menos de 250 empleados y menos
de 10 millones de dólares estadounidenses de ingresos anuales. Las
empresas más grandes y las administraciones públicas necesitan un
plan de pago de Docker:
https://docs.docker.com/subscription/desktop-license/

Si Docker Desktop te pide iniciar sesión o crear una cuenta, omite
ese paso. Denmates no necesita ninguna cuenta de Docker.

INSTALAR

Denmates llega en un archivo o en dos.
  Un archivo: descomprímelo. Obtienes la carpeta «den».
  Dos archivos: pon los dos en la misma carpeta, por ejemplo en
  Descargas. Descomprime solo el más pequeño. Obtienes la carpeta
  «den». El más grande empieza por «den-box» y se queda como está.
  El instalador lo encuentra.

Windows
  1. Clic derecho en el archivo zip y luego «Extraer todo».
  2. Abre la carpeta nueva «den». Haz doble clic en
     install-windows.bat.
  3. ¿Windows muestra una ventana azul «Windows protegió su PC»? Haz
     clic en «Más información» y luego en «Ejecutar de todas formas».

macOS
  1. Abre la carpeta «den». Haz doble clic en install-macos.command.
  2. ¿macOS no abre el archivo? No lo muevas a la papelera si macOS
     lo propone. Abre Ajustes del Sistema y luego «Privacidad y
     seguridad». Más abajo hay una línea sobre install-macos.command.
     Haz clic en «Abrir igualmente».

Linux
  1. Abre la carpeta «den» en un terminal.
  2. Escribe:  bash install-linux.sh

El instalador pregunta tu idioma. Después carga Denmates en Docker,
lo inicia y abre su página. Tarda unos minutos.
En el primer inicio, Denmates trae los programas de IA de internet. La
página dice cuándo están listos.

ABRIR LA PÁGINA

Denmates es una página en tu navegador.
  Windows: doble clic en «Denmates» en el escritorio.
  macOS:   doble clic en «Denmates» en el escritorio.
  Linux:   clic en el icono de Denmates entre tus aplicaciones.
O escribe la dirección en tu navegador. El instalador la dice al
final. Casi siempre es http://localhost:7300

EN EL MÓVIL Y EN LA TABLETA

Sin Tailscale, la página solo se abre en tu ordenador. Con Tailscale
la abres también en el móvil y en la tableta, en la mesa de la cocina
y en el tren. Tailscale tiende una línea privada entre tus
dispositivos. En la página, en «Red», ves cómo se hace.

PARA TODA LA FAMILIA

Cada uno tiene su propia entrada con un PIN y sus propios Mates. Tú
eliges con qué funcionan y qué pueden hacer. Y puedes leer lo que se
escribe. Se prepara en la página, en «Ajustes», en «Para la familia».

LA CARPETA DE TUS MATES

Tus Mates viven en la carpeta DENMATES. Está en tu carpeta personal,
junto a Documentos y Descargas. Cada Mate tiene allí su propia
carpeta. Los archivos son tuyos: puedes abrirlos y copiarlos.

A un Mate que ya no necesitas lo jubilas en la página. Su carpeta
queda entonces en DENMATES, en la carpeta «_archive», y en la página
lo traes de vuelta.

Las habilidades y los conocimientos que comparten todos los Mates
están en DENMATES, en la carpeta «_shared». La ayuda de la página
explica cómo aprende un Mate.

ACTUALIZAR

En la página, en Ajustes, «Versión»: ahí ves si hay una versión nueva,
y basta un clic. Todo se queda.

A mano: borra primero la carpeta antigua «den» de tus descargas. Descarga la
versión nueva, descomprímela e inicia el instalador otra vez. Te
pregunta si quieres conservar lo que hay o empezar de nuevo.
  Conservar: tus Mates, tus inicios de sesión y tus ajustes se quedan.
  Si la versión nueva no se inicia, vuelve a funcionar la versión
  anterior. El instalador te lo dice.
  Empezar de nuevo: Denmates queda como el primer día. La carpeta
  DENMATES antigua se queda en tu ordenador, con la fecha en el
  nombre.

QUITAR

  Windows: doble clic en uninstall-windows.bat.
  macOS:   doble clic en uninstall-macos.command. Si macOS no lo
           abre, ábrelo igual que el instalador.
  Linux:   en un terminal, en la carpeta «den», escribe:
           bash uninstall-linux.sh
La carpeta DENMATES se queda. Al final, el desinstalador dice qué más
queda en tu ordenador.

LICENCIA

Denmates es de código abierto, bajo la licencia AGPL, versión 3 o
posterior. Viene sin garantía. El texto está en el archivo LICENSE.
Las partes hechas por otros se nombran en THIRD_PARTY.md. Lo que tus
Mates escriben para ti es tuyo.
