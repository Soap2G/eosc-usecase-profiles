"""Derived tables. Every number here is computed from data/ and vocab/, never typed by hand.

Only 'now' patterns and requirements are counted. 'later' is reported in its own column.
"""
import csv
from pathlib import Path

HIGH_SHARE = 0.75    # High: at least 6 of 8 use cases
MEDIUM_SHARE = 0.375  # Medium: at least 3 of 8 use cases
STORAGE_LAYERS = {"Storage", "Data access protocol", "Data access and transfer"}


def _ids(items):
    return ", ".join(items)


def _by_id(entries):
    return {e["id"]: e for e in entries}


def tech_matrix(vocab, ucs):
    cols = [u["id"] for u in ucs]
    out = []
    for t in vocab["technologies"]:
        cells = {}
        for u in ucs:
            for ut in u["technologies"]:
                if ut["id"] == t["id"]:
                    cells[u["id"]] = ut["confidence"]
        out.append({"Tech ID": t["id"], "Technology": t["name"], "Layer": t["layer"],
                    **{c: cells.get(c, "") for c in cols},
                    "# UCs (D or V)": len(cells), "# UCs (D)": sum(v == "D" for v in cells.values())})
    return out


def patterns(vocab, ucs):
    out = []
    for p in vocab["patterns"]:
        now = [u["id"] for u in ucs if p["id"] in u["patterns"]["now"]]
        later = [u["id"] for u in ucs if p["id"] in u["patterns"].get("later", [])]
        out.append({"Pattern": p["id"], "Name": p["name"], "# UCs (now)": len(now), "UCs (now)": _ids(now),
                    "# UCs (later)": len(later), "UCs (later)": _ids(later)})
    return out


def requirements(vocab, ucs):
    out = []
    for r in vocab["requirements"]:
        now = [u for u in ucs if r["id"] in u["requirements"]["now"]]
        later = [u["id"] for u in ucs if r["id"] in u["requirements"].get("later", [])]
        share = len(now) / len(ucs)
        priority = "High" if share >= HIGH_SHARE else "Medium" if share >= MEDIUM_SHARE else "Low"
        out.append({"Req ID": r["id"], "Requirement": r["requirement"], "Layer": r["layer"],
                    "# UCs (now)": len(now), "UCs (now)": _ids(u["id"] for u in now),
                    "# Nodes": len({u["node"] for u in now}),
                    "# UCs (later)": len(later), "UCs (later)": _ids(later), "Priority": priority})
    return out


def themes(vocab, ucs):
    return [{"WG theme": t,
             "# UCs (primary)": sum(u["themes"]["primary"] == t for u in ucs),
             "# UCs (primary or secondary)": sum(t in u["themes"].values() for u in ucs)}
            for t in vocab["themes"]]


def questions(vocab, ucs):
    """Questions for coordinators. They come from the data, so a filled field removes its question."""
    techs = _by_id(vocab["technologies"])
    out = []

    def add(u, kind, text):
        out.append({"UC": u["id"], "Ask": u.get("coordinator", ""), "Kind": kind, "Question": text})

    for u in ucs:
        for gap in u.get("gaps", []):
            add(u, "gap", gap)
        for ut in u["technologies"]:
            if ut["confidence"] == "V":
                add(u, "verify", f"Does the use case use {techs[ut['id']]['name']} ({ut['id']})?")
        if not any(ut["confidence"] == "D" and techs[ut["id"]]["layer"] in STORAGE_LAYERS
                   for ut in u["technologies"]):
            add(u, "storage", "Which storage system and which access protocol serve the inputs and outputs?")
        if u.get("data", {}).get("volume", "TBD") == "TBD":
            add(u, "volume", "What is the order of magnitude of data per typical run?")
    return out


def write_all(vocab, ucs, outdir):
    outdir = Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    ucs = sorted(ucs, key=lambda u: (u["node"], int(u["id"].rsplit("UC", 1)[1])))
    tables = {"tech_matrix": tech_matrix(vocab, ucs), "patterns": patterns(vocab, ucs),
              "requirements": requirements(vocab, ucs), "themes": themes(vocab, ucs),
              "questions": questions(vocab, ucs)}
    for name, rows in tables.items():
        with open(outdir / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    return tables
