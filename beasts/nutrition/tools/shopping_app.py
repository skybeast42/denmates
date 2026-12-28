"""shopping_app.py: the week's shopping list as a small program, so that every phone shows the same ticks.

The box runs a copy of this file, work/shopping-list/app.py. tools/share.py lays it there and tells the box; the skill
`server` says how such a program works. To change it, change this file and run tools/share.py again.

It shows the pages that lie in the weeks' folders (tools/pages.py wrote them), the newest week's list first, and adds one
thing to a list: its ticks come from here and go to here. What it keeps lies in its folder data, one file for each week:
{"milk_whole": {"name": "Vollmilch", "by": "Paul", "at": "2026-12-28 17:05"}}. Standard library only.
"""
import datetime, html, http.server, json, os, re, threading, urllib.parse
from pathlib import Path

WORK, DATA = Path(__file__).resolve().parent.parent, Path(os.environ["DEN_DATA"])
LOCK = threading.Lock()                          # two phones at once: one after the other
WEEK = re.compile(r"\d{4}-\d{2}-\d{2}_[\w-]+")   # a week's folder: 2026-12-28_week
SHOWN = re.compile(r"index\.html|shopping\.html|recipe-\d+\.html")
KIND = '<meta name="den-kind" content="other">'
WORDS = {   # below the list: the ticks are everybody's; and in its bar while the phone has no connection, as it happens in a shop
    "de": ("Alle, die diese Liste öffnen, sehen dieselben Haken.", "Keine Verbindung. Deine Haken gehen hinaus, sobald sie wieder da ist."),
    "en": ("Everybody who opens this list sees the same ticks.", "No connection. Your ticks go out as soon as it is back."),
    "fr": ("Tous ceux qui ouvrent cette liste voient les mêmes coches.", "Pas de connexion. Vos coches partent dès qu'elle revient."),
    "es": ("Todos los que abren esta lista ven las mismas marcas.", "Sin conexión. Tus marcas salen en cuanto vuelva."),
    "it": ("Tutti quelli che aprono questa lista vedono le stesse spunte.", "Nessuna connessione. Le tue spunte partono appena torna."),
}
SCRIPT = """
(function () {
  var boxes = [].slice.call(document.querySelectorAll("ul.shop input")), words = %s;
  var waiting = {}, busy = false, again = false;   // waiting: ticks of this phone that the program does not know yet
  var stay = document.getElementById("stay"), bar = document.getElementById("bar"), lost = document.createElement("small");
  if (!boxes.length) return;
  if (stay) stay.textContent = words[0];
  lost.style.cssText = "display:none;font-weight:400;color:var(--soft)"; lost.textContent = words[1]; lost.setAttribute("role", "status");
  if (bar) bar.after(lost);
  function talk() {   // what waits goes out, and everybody's ticks come back
    if (busy) { again = true; return; }
    busy = true;
    var out = Object.assign({}, waiting), ask = Object.keys(out).length ? {method: "POST", body: JSON.stringify(out)} : {};
    if (window.AbortSignal && AbortSignal.timeout) ask.signal = AbortSignal.timeout(10000);
    fetch("ticks", ask).then(function (r) { if (!r.ok) throw r.status; return r.json(); }).then(function (all) {
      Object.keys(out).forEach(function (id) { if (waiting[id] === out[id]) delete waiting[id]; });
      boxes.forEach(function (b) { b.checked = b.id in waiting ? waiting[b.id] : all.indexOf(b.id) >= 0; });
      if (window.show) show();
      lost.style.display = "none";
    }).catch(function () { lost.style.display = "block"; }).then(function () { busy = false; if (again) { again = false; talk(); } });
  }
  boxes.forEach(function (b) { b.addEventListener("change", function () { waiting[b.id] = b.checked; talk(); }); });
  var clear = document.getElementById("clear");
  if (clear) clear.addEventListener("click", function () { boxes.forEach(function (b) { waiting[b.id] = false; }); talk(); });
  document.addEventListener("visibilitychange", function () { if (!document.hidden) talk(); });
  setInterval(function () { if (!document.hidden) talk(); }, 3000);
  talk();
})();
"""


def weeks():
    """The folders of the weeks that have a list, the newest first."""
    return sorted((d.name for d in WORK.iterdir() if WEEK.fullmatch(d.name) and (d / "shopping.html").is_file()), reverse=True)


def title(week):
    found = re.search(r"<title>(.*?)</title>", (WORK / week / "shopping.html").read_text(encoding="utf-8"), re.S)
    return html.unescape(found[1]) if found else week


def names(week):
    """What stands on the list: id -> name. None where the week has no result.json."""
    try:
        return {row["id"]: row["name"] for row in json.loads((WORK / week / "result.json").read_text(encoding="utf-8"))["shopping"]}
    except (OSError, ValueError, KeyError):
        return None


def kept(week):
    """The ticks of a week. A week that was planned again can have another thing under the same id: its tick does not count."""
    try:
        ticks, on_it = json.loads((DATA / f"{week}.json").read_text(encoding="utf-8")), names(week)
    except (OSError, ValueError):
        return {}
    return {i: t for i, t in ticks.items() if on_it is None or on_it.get(i) == t["name"]}


def change(week, asked, by):
    """Take in what one phone ticked, {id: true or false}, and keep it."""
    with LOCK:
        ticks, on_it = kept(week), names(week)
        for i, on in asked.items():
            if on is True and i not in ticks and (on_it is None or i in on_it):
                ticks[i] = {"name": (on_it or {}).get(i, i), "by": by, "at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
            elif on is False:
                ticks.pop(i, None)
        new = DATA / f"{week}.json.new"
        with open(new, "w", encoding="utf-8") as f:
            json.dump(ticks, f, ensure_ascii=False, indent=1)
        os.replace(new, DATA / f"{week}.json")
        return ticks


def shown(week, name):
    """A page of the week as it lies there. A list gets the ticks of all, and below it the way to the weeks before."""
    text = (WORK / week / name).read_text(encoding="utf-8")
    if "den-kind" not in text:
        text = text.replace("<head>", "<head>" + KIND, 1)
    if name != "shopping.html":
        return text
    lang = re.search(r'<html lang="(\w+)"', text)
    more = [f'<a href="../{w}/shopping.html">{html.escape(title(w))}</a>' for w in weeks() if w != week][:3]
    more = f'<p class="soft">{"<br>".join(more)}</p>' if more else ""
    script = SCRIPT % json.dumps(WORDS.get(lang[1] if lang else "", WORDS["en"]), ensure_ascii=False)
    head, _, tail = text.rpartition("</body>")
    return f"{head}{more}<script>{script}</script>\n</body>{tail}"


class Handler(http.server.BaseHTTPRequestHandler):
    def answer(self, body, kind="text/html; charset=utf-8", code=200, **head):
        body = body.encode()
        self.send_response(code)
        for k, v in {"Content-Type": kind, "Content-Length": str(len(body)), **head}.items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def where(self):
        """The address: the week's folder and what is asked of it."""
        week, _, name = urllib.parse.unquote(self.path.split("?")[0]).lstrip("/").partition("/")
        return (week, name or "index.html") if week in weeks() else (None, week)

    def do_GET(self):
        week, name = self.where()
        if week is None and not name and (all_of := weeks()):
            if self.headers.get("X-Den-Who") == "p0":     # the box itself asks what this is: the name without a week, for it holds next week too
                return self.answer(f"<!doctype html><html><head>{KIND}<title>{html.escape(title(all_of[0]).split(',')[0])}</title></head></html>")
            return self.answer("", code=302, Location=f"{all_of[0]}/shopping.html")
        if week and name == "ticks":
            return self.answer(json.dumps(list(kept(week))), "application/json")
        if week and SHOWN.fullmatch(name) and (WORK / week / name).is_file():
            return self.answer(shown(week, name))
        self.send_error(404)

    def do_POST(self):
        week, name = self.where()
        size = int(self.headers.get("Content-Length") or 0)
        if not week or name != "ticks" or size > 100_000:
            return self.send_error(404)
        try:
            asked = json.loads(self.rfile.read(size))
        except ValueError:
            asked = None
        if not isinstance(asked, dict):
            return self.send_error(400)
        self.answer(json.dumps(list(change(week, asked, urllib.parse.unquote(self.headers.get("X-Den-Name") or "")))), "application/json")

    def log_message(self, *a):
        pass


http.server.ThreadingHTTPServer(("127.0.0.1", int(os.environ["PORT"])), Handler).serve_forever()
