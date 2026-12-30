"""Read a Node-facing workbook back into YAML files: the inverse of template.build.

Two tabs are read: UC_Profiles (one file per use case, <node>/<id>.yaml) and Node_Technologies
(one file per Node, <node>/node.yaml). README, Vocab and Summary are generated tabs.
Round trip: the files of the CERN example come back byte for byte. The sheet keeps D and V
technologies in two columns, so import sorts the technology list by number, as the files do.
read() collects every problem and writes nothing: the caller checks the result, then calls write_all.
"""
import re
from datetime import date, datetime
from pathlib import Path

NODE_RE = re.compile(r"^[A-Za-z0-9]+$")          # becomes a folder name
ID_RE = re.compile(r"^[A-Za-z0-9]+-UC[0-9]+$")   # = pattern of 'id' in the schema
NODE_TECH_ORDER = ["tech", "role", "federation_facing", "confidence"]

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
ORDER = ["id", "gravity_id", "node", "title", "type", "coordinator", "lead_node", "offered_by", "nodes_uc_text", "node_use",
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
    if isinstance(v, (datetime, date)):
        raise ValueError(f"'{name}' holds a date, not text")
    return "" if v is None else str(v).strip()


def _split(row, idx, name):
    v = _cell(row, idx, name)
    return [x.strip() for x in str(v).split(",") if x.strip()] if v is not None else []


def _notes(cell):
    """Inverse of template._dnotes: 'openness: ... . volume: ... . access: ...' -> dict.
    Text that does not follow this form cannot be stored (the schema has no free note field): error."""
    if cell is None or not str(cell).strip():
        return {}
    out = {}
    for part in re.split(r"\. (?=(?:openness|volume|access): )", str(cell).strip()):
        key, _, value = part.partition(": ")
        if key not in NOTE_KEYS or not value.strip():
            raise ValueError("'Data notes' must read 'openness: ... . volume: ... . access: ...' "
                             f"(lower case, only these three keys); cannot store: {part[:60]!r}")
        out[key] = value.strip()
    return out


def _ordered(d, order):
    return {k: d[k] for k in order if k in d}


def _uc(row, idx):
    uc = {"id": _s(row, idx, "UC ID"), "node": _s(row, idx, "Node")}
    for col, key in (("Gravity ID", "gravity_id"), ("Title", "title"), ("Type", "type"),
                     ("Coordinator", "coordinator"), ("Lead Node", "lead_node"),
                     ("Nodes involved (UC text)", "nodes_uc_text"),
                     ("What crosses the Node boundary", "crosses_boundary"),
                     ("Implementation status", "implementation_status"),
                     ("Confidence", "confidence"), ("Offered by", "offered_by")):
        if _s(row, idx, col):
            uc[key] = _s(row, idx, col)
    use = []
    for part in _s(row, idx, "Nodes used").split(";"):
        if part.strip():
            node, sep, what = part.partition(":")
            if not sep:
                raise ValueError(f"'Nodes used' must read 'Node: storage, compute; ...', got {part.strip()!r}")
            use.append({"node": node.strip(), "for": [x.strip() for x in what.split(",") if x.strip()]})
    if use:
        uc["node_use"] = use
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
    uc["technologies"] = sorted(techs, key=lambda t: (_num(t["id"]), t["id"]))
    gaps = [x.strip() for x in str(_cell(row, idx, "Gaps and open points") or "").split(";") if x.strip()]
    if gaps:
        uc["gaps"] = gaps
    return uc


def _num(tech_id):
    digits = re.sub(r"\D", "", tech_id)
    return int(digits) if digits else 0


def _headers(rows, n, tab, need):
    if len(rows) < n:
        raise SystemExit(f"import: tab {tab} has no header row: is this a ucprofile workbook?")
    idx = {h: i for i, h in enumerate(rows[n - 1]) if h}
    missing = [h for h in need if h not in idx]
    if missing:
        raise SystemExit(f"import: tab {tab} has no {missing} header(s): is this a ucprofile workbook?")
    return idx


def _read_ucs(ws, errors):
    rows = list(ws.iter_rows(values_only=True))
    idx = _headers(rows, 2, "UC_Profiles", ("UC ID", "Node"))
    ucs, seen = [], {}
    for n, row in enumerate(rows[2:], 3):
        if all(c is None or not str(c).strip() for c in row):
            continue
        where = f"UC_Profiles row {n}"
        try:
            uc = _uc(row, idx)
        except ValueError as e:
            errors.append(f"{where}: {e}")
            continue
        if not uc["id"] or not uc["node"]:
            errors.append(f"{where}: the row has data but no 'UC ID' or no 'Node'")
        elif not ID_RE.match(uc["id"]):
            errors.append(f"{where}: UC ID '{uc['id']}' must look like <Node>-UC<n>")
        elif not NODE_RE.match(uc["node"]):
            errors.append(f"{where}: Node '{uc['node']}' must be letters and digits only")
        elif uc["id"] in seen:
            errors.append(f"{where}: UC ID '{uc['id']}' is already used in row {seen[uc['id']]}")
        else:
            seen[uc["id"]] = n
            ucs.append(uc)
    return ucs


def _read_nodes(ws, errors):
    rows = list(ws.iter_rows(values_only=True))
    idx = _headers(rows, 1, "Node_Technologies", ("Node", "Technology", "Role", "Federation facing", "Confidence"))
    nodes = {}  # lower-case node name -> {"node": name as written, "technologies": [...]}
    for n, row in enumerate(rows[1:], 2):
        try:
            node, tech = _s(row, idx, "Node"), _s(row, idx, "Technology")
            role, ff, conf = _s(row, idx, "Role"), _s(row, idx, "Federation facing"), _s(row, idx, "Confidence")
        except ValueError as e:
            errors.append(f"Node_Technologies row {n}: {e}")
            continue
        if not (node or tech or role or ff or conf):
            continue
        where = f"Node_Technologies row {n}"
        if not node or not tech:
            errors.append(f"{where}: the row needs both 'Node' and 'Technology'")
            continue
        if not NODE_RE.match(node):
            errors.append(f"{where}: Node '{node}' must be letters and digits only")
            continue
        doc = nodes.setdefault(node.lower(), {"node": node, "technologies": []})
        if doc["node"] != node:
            errors.append(f"{where}: Node written as '{node}' and as '{doc['node']}'")
        elif any(t["tech"] == tech for t in doc["technologies"]):
            errors.append(f"{where}: {tech} is listed twice for {node}")
        else:
            entry = {"tech": tech, "role": role, "federation_facing": ff, "confidence": conf}
            doc["technologies"].append(_ordered({k: v for k, v in entry.items() if v}, NODE_TECH_ORDER))
    return list(nodes.values())


def read(workbook):
    """Return (ucs, nodes, errors). ucs: list of use case dicts. nodes: list of node.yaml dicts, or None
    when the workbook has no Node_Technologies rows (older file or blank template): then no node.yaml
    is written and none is changed. errors: list of strings; when it is not empty, write nothing."""
    from openpyxl import load_workbook
    errors = []
    wb = load_workbook(workbook, read_only=True, data_only=True)
    try:
        if "UC_Profiles" not in wb.sheetnames:
            raise SystemExit("import: no UC_Profiles tab: is this a ucprofile workbook?")
        ucs = _read_ucs(wb["UC_Profiles"], errors)
        nodes = _read_nodes(wb["Node_Technologies"], errors) if "Node_Technologies" in wb.sheetnames else []
    finally:
        wb.close()
    return ucs, (nodes or None), errors


def write_all(ucs, nodes, outdir):
    """Write <outdir>/<node>/<id>.yaml for each use case and <outdir>/<node>/node.yaml for each Node.
    Returns the paths. The caller has checked the documents first (read() errors, then model.validate)."""
    outdir = Path(outdir)
    written = []
    for doc, name, order in [(u, u["id"], ORDER) for u in ucs] + [(n, "node", ["node", "technologies"]) for n in nodes or []]:
        d = outdir / doc["node"].lower()
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{name}.yaml"
        path.write_text(yaml_dump(_ordered(doc, order)), encoding="utf-8")
        written.append(path)
    return written


def yaml_dump(doc):
    import yaml
    return yaml.safe_dump(doc, sort_keys=False, allow_unicode=True, width=100)
