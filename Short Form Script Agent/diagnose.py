"""Find what held a short video back, and what works on the account. Import diagnose(), or run on a CSV:

    python diagnose.py posts.csv

Checks go in viewing order (hook, retention, sharing, targeting) and stop at the first weak one, because
fixing a later step is useless while an earlier one leaks. A hook or share rate is weak only when it is
worse than both the account's own median and the general threshold. Those thresholds are creators'
unpublished figures (entry IDs in the comments below).
"""
import csv
import re
import sys
from datetime import date
from statistics import median

NUMBERS = ("duration", "views", "skip_rate", "avg_watch", "shares")
MIN_HISTORY = 5  # below this, a median says little
MIN_GROUP = 3
MATURE_DAYS = 11  # [RB178]
# (max duration in s, average seconds watched by reels that break out) [DA13-DA17]
WATCH = ((30, 8), (60, 13), (90, 18), (float("inf"), 28))

FIXES = {
    "hook": ("Trop de gens partent avant 3 secondes.",
             "Réécrire la première phrase et la première image : sujet clair, douleur réelle, contraste.",
             ["DA02", "UB02", "HK03", "HK27"]),
    "retention": ("Le hook tient, mais les gens partent ensuite.",
                  "Regarder la courbe entre 5 et 10 s, couper le contexte, placer un second hook.",
                  ["DA07", "DA08", "DA09", "UB06"]),
    "sharing": ("On regarde, mais on n'envoie pas.",
                "Choisir le rôle du contenu et la personne à qui on l'enverra, puis réécrire la fin.",
                ["IM26", "JB25", "DN07", "DN10"]),
    "targeting": ("La vidéo est bonne mais peu montrée.",
                  "Vérifier mots ambigus, décor, sujet hors niche, durée sous 3 min et Statut du compte.",
                  ["DA25", "DA29", "KA13", "UA15", "IB21"]),
    "none": ("Aucun point faible net.", "Refaire la même mécanique sur un autre sujet.", ["DN04", "RF18"]),
    "unknown": ("Mesures manquantes.", "Relever skip rate, durée moyenne vue, partages et vues.", ["IM27", "UB02"]),
}


def baseline(history, key):
    values = [p[key] for p in history if p.get(key) is not None]
    return median(values) if len(values) >= MIN_HISTORY else None


def share_rate(post):
    return 100 * post["shares"] / post["views"] if post.get("views") and post.get("shares") is not None else None


def watch_target(duration):
    if duration <= 10:
        return 0.95 * duration
    return next(seconds for limit, seconds in WATCH if duration <= limit)


def diagnose(post, history=()):
    """post and history items: dicts with duration (s), views, skip_rate (%), avg_watch (s), shares, date."""
    history = [p for p in history if p is not post]
    skip, watch, duration, shares = (post.get("skip_rate"), post.get("avg_watch"), post.get("duration"), share_rate(post))
    usual_skip, usual_views = baseline(history, "skip_rate"), baseline(history, "views")
    usual_shares = baseline([{"s": share_rate(p)} for p in history], "s")
    multiple = post["views"] / usual_views if usual_views and post.get("views") is not None else None

    checks = {  # None = not measured
        "hook": None if skip is None else skip <= max(usual_skip or 0, 45),  # [DA03, DA04]
        "retention": None if watch is None or not duration else watch >= watch_target(duration),
        "sharing": None if shares is None else shares >= min(usual_shares if usual_shares is not None else 1, 1),  # [DA21]
    }
    weak = next((step for step, ok in checks.items() if ok is False), None)
    if weak is None and None in checks.values():
        weak = "unknown"
    elif weak is None:
        weak = "targeting" if multiple is not None and multiple < 1 else "none"
    problem, action, refs = FIXES[weak]
    age = (date.today() - date.fromisoformat(post["date"])).days if post.get("date") else None
    return {"step": weak, "problem": problem, "action": action, "refs": refs, "checks": checks,
            "views_multiple": multiple and round(multiple, 2), "share_rate": shares and round(shares, 2),
            "provisional": age is not None and age < MATURE_DAYS}


def patterns(posts, column):
    """Median views multiple per value of a column (hook, topic...), best first, small groups left out."""
    usual = baseline(posts, "views")
    groups = {}
    for p in posts:
        if usual and p.get(column) and p.get("views") is not None:
            groups.setdefault(p[column], []).append(p["views"] / usual)
    return sorted(((name, round(median(v), 2), len(v)) for name, v in groups.items() if len(v) >= MIN_GROUP),
                  key=lambda row: -row[1])


def number(text):
    text = re.sub(r"[\s%]", "", text or "").replace(",", ".")
    return float(text) if text else None


def iso_date(text):
    match = re.fullmatch(r"(\d{1,2})/(\d{1,2})/(\d{4})", text.strip())
    return f"{match[3]}-{int(match[2]):02}-{int(match[1]):02}" if match else text.strip()


def load(path):
    """Read a CSV, including French spreadsheet exports (`;` separator, 1 200, 12,5 %, 31/12/2026)."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        text = f.read()
    rows = csv.DictReader(text.splitlines(), delimiter=";" if ";" in text.split("\n", 1)[0] else ",")
    return [{k: number(v) if k in NUMBERS else iso_date(v or "") if k == "date" else v for k, v in row.items()}
            for row in rows]


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    posts = load(sys.argv[1])
    for p in posts:
        d = diagnose(p, posts)
        details = [f"{d['views_multiple']}x la médiane"] if d["views_multiple"] is not None else []
        details += [f"partage {d['share_rate']} %"] if d["share_rate"] is not None else []
        details += ["provisoire"] if d["provisional"] else []
        print(f"{p.get('title', '?')} ({', '.join(details)})\n  {d['step']} : {d['problem']} {d['action']} "
              f"[{', '.join(d['refs'])}]")
    if len(posts) < MIN_HISTORY:
        print(f"\nMoins de {MIN_HISTORY} vidéos : comparaison au compte impossible, seuils généraux utilisés.")
    for column in ("hook", "topic"):
        for name, multiple, n in patterns(posts, column):
            print(f"\n{column} « {name} » : {multiple}x la médiane ({n} vidéos)", end="")
    print()


if __name__ == "__main__":
    main()
