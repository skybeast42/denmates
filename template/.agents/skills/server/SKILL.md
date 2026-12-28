---
name: server
description: Make a small program that keeps running and remembers things, for example a list that is the same on every phone, a quiz with points or a game for two. Use when what people type or tick must be kept for everybody, or when the person asks for an app or a server.
---
To look at something, or to tick it on one device, a page is enough (skill `page`). Make a small program when it must
remember things for everybody. You write it. The box starts it and keeps it running: never start it yourself.

1. Choose the work folder (`AGENTS.md`, "Where things go"). The program is one file in it: `work/<folder>/app.py`.
2. Copy the example at the end of this skill into that file, with this line:
   `sed -n '/^```python$/,/^```$/p' .agents/skills/server/SKILL.md | sed '1d;$d' > work/<folder>/app.py`
   Then change it into what the person wants. Python 3, standard library only. The page stands inside the file. For its
   look follow the skill `page`, steps 2, 3 and 5.
3. These things must stay as they are in the example, or it does not work:
   - It listens on `127.0.0.1` and on the port `int(os.environ["PORT"])`.
   - What it keeps lies in the folder `os.environ["DEN_DATA"]`. It can write nowhere else. It can read your `work/`.
   - It writes a new file with plain `open`, then `os.replace` puts it in the place of the old one. Not `tempfile`: you
     could not read such a file.
   - In the page every address is relative: `fetch("items")`, never `fetch("/items")`.
   - The page's head has `<meta name="den-kind" content="other">`, or `game`, or `learn` (skill `page`, step 3).
   - What people typed is shown with `textContent`, never with `innerHTML`.
4. Tell the box, with a short name and one line on what it is for:
   `den-serve add shopping "Our shopping list" work/<folder>/app.py`
   It starts the program and prints its address. Put that address into your answer on a line of its own, exactly as
   printed. The person opens it from there, on every device. It also prints who can open it: when others are to use it
   and cannot yet, say in your answer what it prints about that.
5. If it prints that the program does not run, read the last lines it printed, mend the file, and run
   `den-serve start shopping`. `den-serve log shopping` prints the last lines at any time.
6. After every change of the file run `den-serve start shopping`. What the program keeps stays. To change that by
   hand: `den-serve stop shopping`, change the file in `work/<folder>/data/`, `den-serve start shopping`.
7. If the command says that the box can keep no program running here, make a page and say so in one sentence.
8. Say in one sentence what it does. Do not paste the program into the answer.

`den-serve list` shows yours, `den-serve stop <name>` stops one, `den-serve remove <name>` takes it away. You can have three.

Good to know:
- Who asks stands in the request: `self.headers["X-Den-Name"]` is the person's name (read it with
  `urllib.parse.unquote`), `self.headers["X-Den-Child"]` is `1` for a child. Never ask people to type who they are.
- The program can fetch from the internet with `urllib.request`. The page cannot: let the program fetch it and hand it
  on. If the program gets no connection, the internet is switched off for it: tell the person. It never reaches the home network.

The example, a shopping list that is the same on every phone:

```python
import http.server, json, os, threading

FILE = os.path.join(os.environ["DEN_DATA"], "items.json")   # what it keeps
LOCK = threading.Lock()                                      # two phones at once: one after the other

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="den-kind" content="other">
<title>Shopping list</title>
<style>
body { font: 18px/1.4 sans-serif; max-width: 32em; margin: 0 auto; padding: 16px; }
form { display: flex; gap: 8px; }
input[type=text] { flex: 1; min-width: 0; font: inherit; padding: 10px; }
button { font: inherit; padding: 10px 16px; }
ul { list-style: none; padding: 0; }
label { display: flex; gap: 12px; align-items: center; padding: 10px 0; }
input[type=checkbox] { width: 24px; height: 24px; }
.done { opacity: .5; text-decoration: line-through; }
</style>
</head>
<body>
<h1>Shopping list</h1>
<form id="new"><input type="text" id="word" aria-label="What do we need?" placeholder="What do we need?" required><button>Add</button></form>
<ul id="list"></ul>
<script>
let shown = "";
function show(items) {
  if (JSON.stringify(items) === shown) return;
  shown = JSON.stringify(items);
  document.getElementById("list").replaceChildren(...items.map(item => {
    const row = document.createElement("li"), label = document.createElement("label");
    const box = document.createElement("input"), word = document.createElement("span");
    box.type = "checkbox"; box.checked = item.done;
    box.onchange = () => send({id: item.id, done: box.checked});
    word.textContent = item.word; word.className = item.done ? "done" : "";
    label.append(box, word); row.append(label);
    return row;
  }));
}
async function send(change) {   // one change goes to the program, the whole list comes back
  try {
    const answer = await fetch("items", change ? {method: "POST", body: JSON.stringify(change)} : {});
    if (answer.ok) show(await answer.json());
    return answer.ok;
  } catch (error) { return false; }
}
document.getElementById("new").onsubmit = async event => {
  event.preventDefault();
  const word = document.getElementById("word");
  if (await send({word: word.value})) word.value = "";
};
send();
setInterval(() => { if (!document.hidden) send(); }, 3000);   // so each phone sees what the others change
</script>
</body>
</html>
"""


def load():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []


def save(items):
    with open(FILE + ".new", "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)
    os.replace(FILE + ".new", FILE)


def change(asked):
    with LOCK:
        items, word = load(), str(asked.get("word") or "").strip()[:200]
        if word:
            items.append({"id": max([item["id"] for item in items], default=0) + 1, "word": word, "done": False})
        for item in items:
            if item["id"] == asked.get("id"):
                item["done"] = bool(asked.get("done"))
        save(items)
        return items


class Handler(http.server.BaseHTTPRequestHandler):
    def answer(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path == "/":
            self.answer(PAGE.encode(), "text/html; charset=utf-8")
        elif path == "/items":
            self.answer(json.dumps(load()).encode(), "application/json")
        else:
            self.send_error(404)

    def do_POST(self):
        asked = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        self.answer(json.dumps(change(asked)).encode(), "application/json")


http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ["PORT"])), Handler).serve_forever()
```
