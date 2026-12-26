# Denmates

**A team of AI helpers that lives in a box on your own computer.** You give each one a job, write to them in your browser, and they get on with it. They can talk to each other, too.

Denmates is open source and runs on your own computer. It sends us nothing: no account, no copy, no statistics.

![The burrow, as it stands in the browser](docs/overview.jpg)

A burrow, cut open from the side. Every Mate has a chamber, with a lamp that burns brighter while it works. The fox is the concierge: tell it whom you need, and it moves somebody in. There is a second look, a plain floor plan, for people who would rather not be managed by a fox.

## What to do with it

- **Let them argue.** "Discuss with Nutrition whether pineapple belongs on a pizza. You are in favour." They write back and forth, then you get the verdict.
- **Have a party planned.** One Mate does the food, one the quiz, one puts it all on a page that you open on your phone.
- **Grow an expert.** "Become my expert for plants on a hot balcony." It reads good sources, writes down what holds, and names the source with every answer.
- **Hand over the week's dinners.** Recipes as pages, and a shopping list to tick off in the shop.
- **Teach them your way.** Describe a task once and the Mate writes it down as a skill. Say "All Mates should be able to do this", and they can.

![What the Mates wrote to each other about a party](docs/grapevine.jpg)

They do not chat behind your back: every message costs a run, so a Mate rests until somebody writes to it. You can read every word they write to each other.

## Pick the model

- **Free, without a sign-in.** The box starts on a free model at once. After some use it pauses for a while. Some free models learn from what you write, so they are for trying out.
- **Your subscription.** Claude or Mistral, signed in from the box's page.
- **An API key.** With a daily limit in dollars that you set.

Every Mate can have its own. What a Mate knows lies in its files and not in the model: plain text in a folder on your computer, `DENMATES`. So you can change the maker and the Mate carries on. What a Mate is working on goes to the service behind the model you picked, and what it looks up goes to a search service.

## Install it

**Download: https://webex.skybeast.ch/den/** (Windows, macOS, Linux; about 150 MB)

That is version 0.3.1. The source here is ahead of it: `CHANGELOG.md` says what comes with the next version, the Mates' talk in the picture above among it. From then on the files lie here as a release as well.

Unpack the file. You get a folder named "den". In it you start the installer, as it says below for your system.

The installer asks for your language. Then it loads Denmates into Docker, starts it and opens its page. This takes a few minutes. At the first start Denmates fetches the AI programs from the internet. The page says when they are ready.

#### Windows

1. Right-click the zip file and choose "Extract All".
2. Open the new folder "den". Double click `install-windows.bat`.
3. Windows shows a blue window "Windows protected your PC"? Click "More info" there, then "Run anyway".

#### macOS

1. Open the folder "den". Double click `install-macos.command`.
2. macOS does not open the file? Do not move it to the Trash when macOS offers that. Open System Settings, then "Privacy & Security". Further down is a line about `install-macos.command`. Click "Open Anyway" there.

#### Linux

1. Open the folder "den" in a terminal.
2. Type: `bash install-linux.sh`

#### Docker

Denmates needs Docker, the program it runs in. The installer checks whether Docker is there. If it is missing, the installer asks you. If you say yes, on Windows and macOS it fetches Docker Desktop from Docker and installs it. On Linux it then installs Docker with Docker's own script. Otherwise it shows you where to get Docker.

Docker Desktop is Docker's program, under Docker's terms. You accept them in its own window. It is free for personal use and for companies with fewer than 250 employees and less than 10 million US dollars in annual revenue. Larger companies and government bodies need a paid plan from Docker: <https://docs.docker.com/subscription/desktop-license/>

If Docker Desktop asks you to sign in or sign up, skip that. Denmates needs no Docker account.

The file `README.txt` in the folder "den" says how to update and remove Denmates.

<details>
<summary>Deutsch</summary>

Entpacke die Datei. Du bekommst den Ordner „den“. Darin startest du den Installer, wie es unten für dein System steht.

Der Installer fragt nach deiner Sprache. Dann lädt er Denmates in Docker, startet es und öffnet die Seite von Denmates. Das dauert ein paar Minuten. Beim ersten Start holt Denmates die KI-Programme aus dem Internet. Die Seite von Denmates sagt, wann sie bereit sind.

#### Windows

1. Rechtsklick auf die Zip-Datei, dann „Alle extrahieren“.
2. Öffne den neuen Ordner „den“. Doppelklick auf `install-windows.bat`.
3. Zeigt Windows ein blaues Fenster „Der Computer wurde durch Windows geschützt“? Klicke dort auf „Weitere Informationen“, dann auf „Trotzdem ausführen“.

#### macOS

1. Öffne den Ordner „den“. Doppelklick auf `install-macos.command`.
2. Öffnet macOS die Datei nicht? Lege sie nicht in den Papierkorb, wenn macOS das anbietet. Öffne die Systemeinstellungen, dann „Datenschutz & Sicherheit“. Weiter unten steht eine Zeile zu `install-macos.command`. Klicke dort auf „Dennoch öffnen“.

#### Linux

1. Öffne den Ordner „den“ in einem Terminal.
2. Tippe: `bash install-linux.sh`

#### Docker

Denmates braucht Docker. In diesem Programm läuft Denmates. Der Installer sieht nach, ob Docker da ist. Fehlt es, fragt er dich. Sagst du Ja, holt er unter Windows und macOS Docker Desktop von Docker und installiert es. Unter Linux installiert er dann Docker mit Dockers eigenem Skript. Sonst zeigt er dir, wo du Docker bekommst.

Docker Desktop ist ein Programm von Docker und steht unter Dockers Bedingungen. Du stimmst ihnen in seinem eigenen Fenster zu. Es ist kostenlos für den privaten Gebrauch und für Firmen mit weniger als 250 Beschäftigten und weniger als 10 Millionen US-Dollar Jahresumsatz. Größere Firmen und staatliche Stellen brauchen ein kostenpflichtiges Abo von Docker: <https://docs.docker.com/subscription/desktop-license/>

Fragt Docker Desktop nach einer Anmeldung oder einem Konto, überspringe das. Denmates braucht kein Konto bei Docker.

Die Datei `README.txt` im Ordner „den“ sagt, wie du Denmates aktualisierst und entfernst.

</details>

<details>
<summary>Français</summary>

Décompressez le fichier. Vous obtenez le dossier « den ». Vous y lancez l'installateur, comme indiqué plus bas pour votre système.

L'installateur demande votre langue. Puis il charge Denmates dans Docker, le démarre et ouvre sa page. Cela prend quelques minutes. Au premier démarrage, Denmates va chercher les programmes d'IA sur Internet. La page dit quand ils sont prêts.

#### Windows

1. Clic droit sur le fichier zip, puis « Extraire tout ».
2. Ouvrez le nouveau dossier « den ». Double-cliquez sur `install-windows.bat`.
3. Windows affiche une fenêtre bleue « Windows a protégé votre ordinateur » ? Cliquez sur « Informations complémentaires », puis sur « Exécuter quand même ».

#### macOS

1. Ouvrez le dossier « den ». Double-cliquez sur `install-macos.command`.
2. macOS n'ouvre pas le fichier ? Ne le mettez pas à la corbeille si macOS le propose. Ouvrez Réglages Système, puis « Confidentialité et sécurité ». Plus bas se trouve une ligne sur `install-macos.command`. Cliquez sur « Ouvrir quand même ».

#### Linux

1. Ouvrez le dossier « den » dans un terminal.
2. Tapez : `bash install-linux.sh`

#### Docker

Denmates a besoin de Docker, le programme dans lequel il tourne. L'installateur vérifie si Docker est là. S'il manque, l'installateur vous pose la question. Si vous dites oui, sous Windows et macOS, il télécharge Docker Desktop chez Docker et l'installe. Sous Linux, il installe alors Docker avec le script de Docker. Sinon, il vous montre où trouver Docker.

Docker Desktop est le programme de Docker, soumis aux conditions de Docker. Vous les acceptez dans sa propre fenêtre. Il est gratuit pour un usage personnel et pour les entreprises de moins de 250 employés et de moins de 10 millions de dollars américains de chiffre d'affaires annuel. Les entreprises plus grandes et les administrations publiques ont besoin d'un abonnement payant de Docker : <https://docs.docker.com/subscription/desktop-license/>

Si Docker Desktop vous demande de vous connecter ou de créer un compte, passez cette étape. Denmates n'a pas besoin de compte Docker.

Le fichier `README.txt` du dossier « den » dit comment mettre à jour et supprimer Denmates.

</details>

<details>
<summary>Español</summary>

Descomprime el archivo. Obtienes la carpeta «den». En ella inicias el instalador, como se indica abajo para tu sistema.

El instalador pregunta tu idioma. Después carga Denmates en Docker, lo inicia y abre su página. Tarda unos minutos. En el primer inicio, Denmates trae los programas de IA de internet. La página dice cuándo están listos.

#### Windows

1. Clic derecho en el archivo zip y luego «Extraer todo».
2. Abre la carpeta nueva «den». Haz doble clic en `install-windows.bat`.
3. ¿Windows muestra una ventana azul «Windows protegió su PC»? Haz clic en «Más información» y luego en «Ejecutar de todas formas».

#### macOS

1. Abre la carpeta «den». Haz doble clic en `install-macos.command`.
2. ¿macOS no abre el archivo? No lo muevas a la papelera si macOS lo propone. Abre Ajustes del Sistema y luego «Privacidad y seguridad». Más abajo hay una línea sobre `install-macos.command`. Haz clic en «Abrir igualmente».

#### Linux

1. Abre la carpeta «den» en un terminal.
2. Escribe: `bash install-linux.sh`

#### Docker

Denmates necesita Docker, el programa en el que funciona. El instalador comprueba si Docker está. Si falta, el instalador te pregunta. Si dices que sí, en Windows y macOS descarga Docker Desktop de Docker y lo instala. En Linux instala entonces Docker con el script de Docker. Si no, te muestra dónde conseguir Docker.

Docker Desktop es el programa de Docker y está sujeto a las condiciones de Docker. Las aceptas en su propia ventana. Es gratuito para uso personal y para empresas con menos de 250 empleados y menos de 10 millones de dólares estadounidenses de ingresos anuales. Las empresas más grandes y las administraciones públicas necesitan un plan de pago de Docker: <https://docs.docker.com/subscription/desktop-license/>

Si Docker Desktop te pide iniciar sesión o crear una cuenta, omite ese paso. Denmates no necesita ninguna cuenta de Docker.

El archivo `README.txt` de la carpeta «den» dice cómo actualizar y quitar Denmates.

</details>

## Work on it

`DEVELOPING.md` says where things lie, how it works and how to start the box from this folder. `CONTRIBUTING.md` says how to take part and names good first things: a Mate for the library, a language, an animal.

## Licence

Copyright (C) 2026 SkyBeast GmbH. Denmates is free software under the GNU Affero General Public License, version 3 or (at your option) any later version: see `LICENSE`. It comes without any warranty.

- What your Mates write for you is yours. The files a Mate starts from (`template/`, `beasts/`) are under MIT-0 (`LICENSE-MATES`), so a Mate's folder carries no licence condition.
- The AGPL covers Denmates' code and drawings, not the files under MIT-0 and not the typefaces, which are under the SIL Open Font License (`server/static/fonts/`). It grants no rights to the names Denmates and SkyBeast or to SkyBeast's wordmark. A changed version must be clearly marked as changed and must not use these
  names to suggest that SkyBeast made or endorses it.
- The parts of others are named in `THIRD_PARTY.md`.
- The versions up to 0.4.1 were under the MIT licence and stay so for whoever has them.
- Claude, Mistral, Docker and the other names of products belong to their makers, who have nothing to do with Denmates.

Denmates is made by [SkyBeast](https://skybeast.ch), a small company in Switzerland. It fell out of building our own team of agents: the same idea, scaled down and packed up so that anybody can play with it. It is an early version. Things will break; tell us.
