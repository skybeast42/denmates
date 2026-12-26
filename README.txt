DENMATES

Deutsch:   gleich hier unten.
English:   further down, under "ENGLISH".
Français : plus bas, sous « FRANÇAIS ».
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

Lade die neue Version herunter, entpacke sie und starte den Installer
noch einmal. Deine Mates, deine Anmeldungen und deine Einstellungen
bleiben. Startet die neue Version nicht, läuft wieder die Version
davor. Der Installer sagt es dir.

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

Download the new version, unpack it and start the installer again.
Your Mates, your sign-ins and your settings stay. If the new version
does not start, the version before runs again. The installer tells
you so.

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

Téléchargez la nouvelle version, décompressez-la et relancez
l'installateur. Vos Mates, vos connexions et vos réglages restent.
Si la nouvelle version ne démarre pas, la version précédente tourne
de nouveau. L'installateur vous le dit.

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

Descarga la versión nueva, descomprímela e inicia el instalador otra
vez. Tus Mates, tus inicios de sesión y tus ajustes se quedan. Si la
versión nueva no se inicia, vuelve a funcionar la versión anterior.
El instalador te lo dice.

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
