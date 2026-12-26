# Copyright (C) 2026 SkyBeast GmbH. SPDX-License-Identifier: AGPL-3.0-or-later
"""How much a Mate reads at a fresh start before its first word, measured without a box or an AI program.

usage: python3 tests/fresh_start_size.py <apps/den folder> <empty scratch folder>

A new Mate is made with den-spawn in the scratch folder, one message ("Hallo") is open, and what the Mate reads
before it answers is added up, in characters (about four of them make a token):

  Claude Code       the task the box hands it (the message, its own files, what all Mates know and share), the rules
                    AGENTS.md (CLAUDE.md imports them), and the name and description of each skill in its skills
                    folder, which Claude Code lists by itself.
  OpenCode, Vibe    the plain task, AGENTS.md, the skill tick, the four files that skill has the Mate read (ROLE.md,
                    MASTERPLAN.md, STATE.md, guidance/person.md), and what the commands of the skill's first step
                    print (den-know; den-skills where the box has it).

Two Mates are measured: one as den-spawn made it, and one with a skill of its own while all Mates share one
skill and one field (only where the box can share). When the folder lies in a git repository, the same is
measured for the box as it was before the template's number last changed, taken out of the history, and both
are printed side by side. Nothing in the repository is touched, and no home but the scratch folder's is used.
"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path


def one(tree, scratch):
    """Measure one tree of the box (bin, template, beasts, server), in a process of its own."""
    tree, scratch = Path(tree).resolve(), Path(scratch).resolve()
    beasts, conf, home = scratch / "beasts", scratch / "conf", scratch / "home"
    for d in (beasts, conf, home):
        d.mkdir(parents=True)
    os.environ.update(DEN_CONF=str(conf), DEN_BEASTS=str(beasts), DEN_APP=str(tree), HOME=str(home), TZ="UTC",
                      GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1")
    os.environ["PATH"] = str(tree / "bin") + ":" + os.environ["PATH"]
    for k in ("DEN_AGENT", "DEN_LANGUAGE", "DEN_PASSWORD", "DEN_OPENCODE_MODEL", "DEN_CLAUDE_MODEL", "DEN_VIBE_MODEL"):
        os.environ.pop(k, None)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(tree / "server"))
    import den
    den.installed = lambda h: False
    den.log = lambda *a: None
    den.save_settings({"language": "Deutsch"})
    shares = (tree / "bin" / "den-skills").is_file()

    def said(mate, *cmd):
        if not (tree / "bin" / cmd[0]).is_file():
            return ""
        return subprocess.run(list(cmd), cwd=beasts / mate, capture_output=True, text=True, env=dict(os.environ, DEN_AGENT=mate)).stdout

    def measure(mate, harness):
        d = beasts / mate
        subprocess.run(["den-spawn", mate, harness, "Hilft im Haushalt."], check=True, capture_output=True)
        return d

    def read(d, harness):
        first = den.post_message(d, "Hallo") + ".md"
        agents = len((d / "AGENTS.md").read_text())
        if harness == "claude":
            task = den.tick_prompt(d, [first], True, "claude") + "\n\n" + den.task_tail("Deutsch").strip()
            listed = 0
            for f in sorted((d / ".agents" / "skills").glob("*/SKILL.md")):
                m = re.match(r"---\n(.*?)\n---\n", f.read_text(), re.S)
                listed += len(m.group(1)) if m else 0
            parts = {"the task": len(task), "AGENTS.md": agents, "the skills' names and descriptions": listed}
        else:
            task = den.TICK_PROMPT + den.task_tail("Deutsch")
            files = sum(len((d / rel).read_text()) for rel in ("ROLE.md", "MASTERPLAN.md", "STATE.md", "guidance/person.md"))
            parts = {"the task": len(task), "AGENTS.md": agents, "the skill tick": len((d / ".agents" / "skills" / "tick" / "SKILL.md").read_text()),
                     "its four files": files, "den-know": len(said(d.name, "den-know")), "den-skills": len(said(d.name, "den-skills"))}
        (d / "talk" / "inbox" / first).unlink()
        return {"parts": parts, "sum": sum(parts.values())}

    out = {"template": (tree / "template" / ".den_template").read_text().strip(), "new": {}, "learned": {}}
    for harness in ("claude", "opencode", "vibe"):
        out["new"][harness] = read(measure("new" + harness, harness), harness)
    if shares:
        giver = measure("giver", "opencode")
        own = "---\nname: {n}\ndescription: Sum up the week in five sentences. Use when the person asks for the weekly summary.\n---\n1. Read STATE.md.\n2. Write five sentences.\n"
        for n in ("weekly-summary",):
            (giver / ".agents" / "skills" / n).mkdir()
            (giver / ".agents" / "skills" / n / "SKILL.md").write_text(own.format(n=n))
        (giver / "guidance" / "balcony").mkdir()
        (giver / "guidance" / "balcony" / "README.md").write_text("Which plants survive frost on a north balcony?\n")
        (giver / "guidance" / "balcony" / "notes.md").write_text("- Ivy survives frost [1]\n")
        said("giver", "den-skills", "share", "skill", "weekly-summary")
        said("giver", "den-skills", "share", "field", "balcony")
        for harness in ("claude", "opencode", "vibe"):
            d = measure("has" + harness, harness)
            (d / ".agents" / "skills" / "letters").mkdir()
            (d / ".agents" / "skills" / "letters" / "SKILL.md").write_text(own.format(n="letters").replace("Sum up the week in five sentences", "Write a letter in the family's style").replace("the weekly summary", "a letter"))
            out["learned"][harness] = read(d, harness)
    print(json.dumps(out))


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--one":
        return one(sys.argv[2], sys.argv[3])
    if len(sys.argv) != 3:
        sys.exit("usage: python3 tests/fresh_start_size.py <apps/den folder> <empty scratch folder>")
    app, scratch = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    if scratch.exists() and any(scratch.iterdir()):
        sys.exit("the scratch folder must be empty")
    scratch.mkdir(parents=True, exist_ok=True)
    trees = {"today": scratch / "today"}
    for part in ("bin", "template", "beasts", "server"):
        shutil.copytree(app / part, trees["today"] / part, symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
    git = lambda *a, **k: subprocess.run(["git", "-C", str(app), *a], capture_output=True, **k)
    number = (app / "template" / ".den_template").read_text().strip()
    for c in git("log", "--format=%H", "-n", "200", text=True).stdout.split():
        was = git("show", f"{c}:./template/.den_template", text=True)
        if was.returncode == 0 and was.stdout.strip() != number:
            (scratch / "before").mkdir()
            tar = git("archive", c, "bin", "template", "beasts", "server")
            if tar.returncode == 0 and subprocess.run(["tar", "-x", "-C", str(scratch / "before")], input=tar.stdout).returncode == 0:
                trees = {"before": scratch / "before", **trees}
                print(f"before: the box at {c[:7]}, template {was.stdout.strip()}")
            break
    got = {}
    for name, tree in trees.items():
        r = subprocess.run([sys.executable, "-B", __file__, "--one", str(tree), str(scratch / ("run-" + name))], capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"{name}: {r.stderr.strip()[-400:]}")
        got[name] = json.loads(r.stdout.strip().splitlines()[-1])
    tokens = lambda n: f"{n} characters, about {round(n / 4 / 10) * 10} tokens"
    for name, g in got.items():
        print(f"\n{name}: template {g['template']}")
        for case, title in (("new", "a new Mate"), ("learned", "a Mate with one skill of its own; all Mates share one skill and one field")):
            for harness, r in g[case].items():
                print(f"  {title}, {harness}: {tokens(r['sum'])}  ({', '.join(f'{k} {v}' for k, v in r['parts'].items())})")
    if "before" in got:
        print("\nmore than before, for a new Mate:")
        for harness in ("claude", "opencode", "vibe"):
            a, b = got["before"]["new"][harness]["sum"], got["today"]["new"][harness]["sum"]
            print(f"  {harness}: {a} -> {b} characters (+{b - a}, about +{round((b - a) / 4 / 10) * 10} tokens, +{(b - a) * 100 // a} %)")


if __name__ == "__main__":
    main()
