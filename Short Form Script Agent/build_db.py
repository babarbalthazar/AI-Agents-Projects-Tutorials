"""Validate knowledge/*.jsonl, then build knowledge.db (SQLite + FTS5) and KNOWLEDGE.md (same content, readable).

Every entry carries a short verbatim quote. When the transcript is available locally, the quote
must be found in it within WINDOW seconds of the entry's timestamp, or the build fails.
"""
import json
import re
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).parent
WINDOW = 45
TYPES = {"principle", "framework", "technique", "mistake", "template", "example", "metric", "process"}
STAGES = {  # in the order KNOWLEDGE.md presents them
    "hook": "Hook", "structure": "Structure du script", "story": "Storytelling", "idea": "Idées et angles",
    "virality": "Viralité : pourquoi on partage", "algorithm": "Algorithme : comment la diffusion se décide",
    "delivery": "Ton et rythme", "visual": "Visuel", "production": "Production et montage",
    "distribution": "Plateformes et communauté", "analytics": "Mesure et diagnostic", "strategy": "Marque et stratégie",
    "business": "Monétisation", "team": "Équipe"}
EVIDENCE = {  # who stands behind the claim; entries without the field are "opinion"
    "platform": "parole de la plateforme", "research": "recherche", "data": "données d'un créateur, non publiées",
    "opinion": "avis de l'auteur"}
SCOPES = {"short", "long", "any"}  # the format the speaker is talking about
REQUIRED = {"id", "source", "ts", "type", "stage", "scope", "priority", "title", "content", "quote", "tags"}


def seconds(ts):
    total = 0
    for part in ts.split(":"):
        total = total * 60 + int(part)
    return total


def link(e, sources):
    return f"https://www.youtube.com/watch?v={sources[e['source']]['video_id']}&t={seconds(e['ts'])}s"


def norm(text):
    return " ".join(re.findall(r"[a-z0-9]+", text.lower().replace("'", "").replace("’", "")))


def load_entries():
    for path in sorted((ROOT / "knowledge").glob("*.jsonl")):
        for n, line in enumerate(path.read_text().splitlines(), 1):
            if line.strip():
                try:
                    yield f"{path.name}:{n}", {"evidence": "opinion", **json.loads(line)}
                except json.JSONDecodeError as e:
                    sys.exit(f"{path.name}:{n}: {e}")


def check(entries, sources, transcripts):
    errors, seen = [], set()
    for where, e in entries:
        missing = REQUIRED - e.keys()
        if missing:
            errors.append(f"{where}: missing {sorted(missing)}")
            continue
        if e["id"] in seen:
            errors.append(f"{where}: duplicate id {e['id']}")
        seen.add(e["id"])
        for field, allowed in (("type", TYPES), ("stage", STAGES), ("scope", SCOPES),
                               ("priority", {1, 2, 3}), ("evidence", EVIDENCE), ("source", sources.keys())):
            if e[field] not in allowed:
                errors.append(f"{where}: bad {field} {e[field]!r}")
        segments = transcripts.get(e["source"])
        if segments:
            t = seconds(e["ts"])
            near = norm(" ".join(s["text"] for s in segments if abs(s["start"] - t) <= WINDOW))
            if f" {norm(e['quote'])} " not in f" {near} ":
                errors.append(f"{where}: quote not in transcript near {e['ts']}: {e['quote']!r}")
    return errors


def to_markdown(entries, sources):
    out = ["# Base de connaissances : scripts et contenus courts", "",
           "Fichier généré par `build_db.py`, ne pas modifier à la main. P1 = essentiel, P2 = utile, P3 = contexte.", "",
           "Chaque fiche indique la date de sa source et qui soutient l'affirmation : "
           + ", ".join(EVIDENCE.values()) + ".", ""]
    out += [f"- **{s['key']}** : {s['author']}, [{s['title']}](https://www.youtube.com/watch?v={s['video_id']}) ({s['duration']}, {s['published']})"
            for s in sources.values()]
    for stage, label in STAGES.items():
        group = sorted((e for _, e in entries if e["stage"] == stage), key=lambda e: e["priority"])
        out += ["", f"## {label} ({len(group)})"]
        for e in group:
            out += ["", f"### [{e['id']}] {e['title']}", f"P{e['priority']} · {e['type']} · format {e['scope']} · "
                    f"{EVIDENCE[e['evidence']]} · {sources[e['source']]['published']}", "",
                    e["content"], "", f"> « {e['quote']} » ([{e['source']} {e['ts']}]({link(e, sources)}))"]
    return "\n".join(out) + "\n"


def main():
    sources = {s["key"]: s for s in json.loads((ROOT / "sources.json").read_text())}
    transcripts = {}
    for key in sources:
        path = ROOT / "transcripts" / f"{key}.json"
        if path.exists():
            transcripts[key] = json.loads(path.read_text())["segments"]
    entries = list(load_entries())
    errors = check(entries, sources, transcripts)
    if errors:
        sys.exit("\n".join(errors))

    db_path = ROOT / "knowledge.db"
    db_path.unlink(missing_ok=True)
    db = sqlite3.connect(db_path)
    db.executescript("""
        CREATE TABLE sources(key TEXT PRIMARY KEY, video_id TEXT, author TEXT, title TEXT, duration TEXT, published TEXT);
        CREATE TABLE entries(id TEXT PRIMARY KEY, source TEXT REFERENCES sources(key), ts TEXT, url TEXT,
            type TEXT, stage TEXT, scope TEXT, priority INTEGER, evidence TEXT, published TEXT, title TEXT, content TEXT, quote TEXT, tags TEXT);
        CREATE VIRTUAL TABLE entries_fts USING fts5(id UNINDEXED, title, content, quote, tags,
            tokenize="unicode61 remove_diacritics 2");
    """)
    for s in sources.values():
        db.execute("INSERT INTO sources VALUES(:key,:video_id,:author,:title,:duration,:published)", s)
    for _, e in entries:
        row = {**e, "tags": ", ".join(e["tags"]), "url": link(e, sources),
               "published": sources[e["source"]]["published"]}
        db.execute("""INSERT INTO entries VALUES(:id,:source,:ts,:url,:type,:stage,:scope,:priority,
                      :evidence,:published,:title,:content,:quote,:tags)""", row)
        db.execute("INSERT INTO entries_fts VALUES(:id,:title,:content,:quote,:tags)", row)
    db.commit()
    (ROOT / "KNOWLEDGE.md").write_text(to_markdown(entries, sources))
    unchecked = sorted({e["source"] for _, e in entries} - transcripts.keys())
    print(f"{len(entries)} entries -> {db_path.name}, KNOWLEDGE.md")
    if unchecked:
        print(f"quotes NOT checked (no local transcript): {', '.join(unchecked)}")


if __name__ == "__main__":
    main()
