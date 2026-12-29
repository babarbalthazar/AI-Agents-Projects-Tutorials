"""Search the knowledge base. Import search() as an agent tool, or run it from the command line:

    python search.py "accroche curiosité" --stage hook --limit 5
"""
import argparse
import json
import re
import sqlite3
from pathlib import Path

DB = Path(__file__).parent / "knowledge.db"

STOPWORDS = set("""a ai as au aux avec ce ces cette comment dans de des du elle en est et il je la le les leur ma mais me mes
    moi mon ne nos notre on ou par pas pour qu que quel quelle qui sa sans se ses si son sont sur ta te tes ton tu un une vos
    votre vous an and are at be do does for how i in is it my not of or that the this to what why with you your""".split())


def search(query="", stage=None, type=None, source=None, scope=None, evidence=None, limit=8):
    """Best entries for the query (any word matches), most important first when the query is empty."""
    where, params = [], []
    for column, value in (("stage", stage), ("type", type), ("source", source), ("scope", scope),
                          ("evidence", evidence)):
        if value:
            where.append(f"e.{column} = ?")
            params.append(value)
    words = re.findall(r"\w+", query.lower())
    words = [w for w in words if w not in STOPWORDS] or words
    if words:
        where.insert(0, "entries_fts MATCH ?")
        params.insert(0, " OR ".join(f'"{w}"*' if len(w) > 3 else f'"{w}"' for w in words))
        # bm25 is negative (lower is better); title and tags weigh more, core entries get a boost
        order = "bm25(entries_fts, 0, 4, 1, 1, 3) * (1.6 - 0.2 * e.priority)"
    else:
        order = "e.priority, e.id"
    sql = "SELECT e.* FROM entries e JOIN entries_fts ON entries_fts.id = e.id"
    if where:
        sql += " WHERE " + " AND ".join(where)
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in db.execute(f"{sql} ORDER BY {order} LIMIT ?", [*params, limit])]
    finally:
        db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query", nargs="?", default="")
    for name in ("stage", "type", "source", "scope", "evidence"):
        p.add_argument(f"--{name}")
    p.add_argument("--limit", type=int, default=8)
    p.add_argument("--json", action="store_true")
    a = vars(p.parse_args())
    as_json = a.pop("json")
    rows = search(**a)
    if as_json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
    else:
        for r in rows:
            print(f"[{r['id']}] {r['title']}  ({r['stage']}/{r['type']}, P{r['priority']}, "
                  f"{r['evidence']}, {r['published']})\n"
                  f"  {r['content']}\n  « {r['quote']} »\n  {r['url']}\n")
