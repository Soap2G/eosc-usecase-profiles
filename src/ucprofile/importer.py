"""Read a Node-facing workbook back into YAML use case files: the inverse of template.build.

Only the UC_Profiles tab is read; README, Vocab and Summary are generated tabs.
Round trip: every field of the CERN example comes back unchanged. The one normalisation
is the order of the technology list: the sheet keeps D and V in two columns, so import
writes all D entries first, then all V entries (the (id, confidence) pairs themselves
are preserved exactly, and nothing in the schema or the derived tables depends on order).
"""
import re
from pathlib import Path

NOTE_KEYS = ("openness", "volume", "access")
LIST_COLS = {  # column header -> (separator, target list)
    "Data access": (",", None),
    "Software environment": (",", None),
    "Patterns (now)": (",", None),
    "Patterns (later)": (",", None),
    "Requirements (now)": (",", None),
    "Requirements (later)": (",", None),
    "Technologies (D)": (",", "D"),
    "Technologies (V)": (",", "V"),
}

# key order in the written YAML files (matches the schema order)
ORDER = ["id", "gravity_id", "node", "title", "type", "coordinator", "lead_node", "nodes_uc_text",
         "catalogue", "themes", "target_users", "data", "compute", "patterns", "crosses_boundary",
         "requirements", "technologies", "implementation_status", "gaps", "confidence"]
DATA_ORDER = ["openness", "openness_note", "sources", "volume", "volume_note", "access", "access_note"]
COMPUTE_ORDER = ["profile", "orchestration", "software_env", "software_env_note", "mode"]
CAT_ORDER = ["status", "url", "nodes", "note"]


def _cell(row, idx, name):
    i = idx.get(name)
    return None if i is None or i >= len(row) else row[i]


def _s(row, idx, name):
    v = _cell(row, idx, name)
    return "" if v is None else str(v).strip()


def _split(row, idx, name):
    v = _cell(row, idx, name)
    return [x.strip() for x in str(v).split(",") if x.strip()] if v is not None else []


def _notes(cell):
    """Inverse of template._dnotes: 'openness: ... . volume: ... . access: ...' -> dict."""
    if cell is None:
        return {}
    out = {}
    for part in re.split(r"\. (?=(?:openness|volume|access): )", str(cell)):
        key, _, value = part.partition(": ")
        if key.strip() in NOTE_KEYS and value.strip():
            out[key.strip()] = value.strip()
    return out


def _ordered(d, order):
    return {k: d[k] for k in order if k in d}


def parse(workbook):
    """Return the use case profiles in the UC_Profiles tab as a list of dicts (schema shape)."""
    from openpyxl import load_workbook
    ws = load_workbook(workbook, read_only=True, data_only=True)["UC_Profiles"]
    rows = list(ws.iter_rows(values_only=True))
    idx = {h: i for i, h in enumerate(rows[1]) if h}
    if "UC ID" not in idx or "Node" not in idx:
        raise SystemExit("import: no 'UC ID'/'Node' headers in row 2 of UC_Profiles: is this a ucprofile workbook?")
    ucs = []
    for row in rows[2:]:
        if not _s(row, idx, "UC ID"):
            continue
        uc = {"id": _s(row, idx, "UC ID"), "node": _s(row, idx, "Node")}
        for col, key in (("Gravity ID", "gravity_id"), ("Title", "title"), ("Type", "type"),
                         ("Coordinator", "coordinator"), ("Lead Node", "lead_node"),
                         ("Nodes involved (UC text)", "nodes_uc_text"),
                         ("What crosses the Node boundary", "crosses_boundary"),
                         ("Implementation status", "implementation_status"),
                         ("Confidence", "confidence")):
            if _s(row, idx, col):
                uc[key] = _s(row, idx, col)
        cat = {}
        for col, key in (("Catalogue status", "status"), ("Catalogue link", "url"),
                         ("Nodes involved (catalogue)", "nodes"), ("Catalogue note", "note")):
            if _s(row, idx, col):
                cat[key] = _s(row, idx, col)
        if cat:
            uc["catalogue"] = _ordered(cat, CAT_ORDER)
        themes = {"primary": _s(row, idx, "Primary WG theme")}
        if _s(row, idx, "Secondary WG theme"):
            themes["secondary"] = _s(row, idx, "Secondary WG theme")
        uc["themes"] = _ordered(themes, ["primary", "secondary"])
        if _s(row, idx, "Target users"):
            uc["target_users"] = _s(row, idx, "Target users")

        notes = _notes(_cell(row, idx, "Data notes"))
        data = {}
        for col, key in (("Data openness", "openness"), ("Data volume", "volume"),
                         ("Data sources and location", "sources")):
            if _s(row, idx, col):
                data[key] = _s(row, idx, col)
        data.update({f"{k}_note": v for k, v in notes.items()})
        # the section exists, so the list fields are written even when empty (empty = not stated)
        data["access"] = _split(row, idx, "Data access")
        if data:
            uc["data"] = _ordered(data, DATA_ORDER)

        compute = {}
        for col, key in (("Compute profile", "profile"), ("Orchestration and workflow language", "orchestration"),
                         ("Compute notes", "software_env_note"), ("Interactive / batch", "mode")):
            if _s(row, idx, col):
                compute[key] = _s(row, idx, col)
        compute["software_env"] = _split(row, idx, "Software environment")
        if any(compute.values()):
            uc["compute"] = _ordered(compute, COMPUTE_ORDER)

        patterns = {"now": _split(row, idx, "Patterns (now)")}
        later = _split(row, idx, "Patterns (later)")
        if later:
            patterns["later"] = later
        uc["patterns"] = patterns
        requirements = {"now": _split(row, idx, "Requirements (now)")}
        later = _split(row, idx, "Requirements (later)")
        if later:
            requirements["later"] = later
        uc["requirements"] = requirements
        techs = [{"id": t, "confidence": "D"} for t in _split(row, idx, "Technologies (D)")]
        techs += [{"id": t, "confidence": "V"} for t in _split(row, idx, "Technologies (V)")]
        uc["technologies"] = techs
        gaps = [x.strip() for x in str(_cell(row, idx, "Gaps and open points") or "").split(";") if x.strip()]
        if gaps:
            uc["gaps"] = gaps
        ucs.append(uc)
    return ucs


def write_all(ucs, outdir):
    """Write one YAML file per use case at <outdir>/<node>/<id>.yaml. Returns the paths."""
    outdir = Path(outdir)
    written = []
    for uc in ucs:
        d = outdir / uc["node"].lower()
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{uc['id']}.yaml"
        text = yaml_dump(_ordered(uc, ORDER))
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written


def yaml_dump(uc):
    import yaml
    return yaml.safe_dump(uc, sort_keys=False, allow_unicode=True, width=120)
