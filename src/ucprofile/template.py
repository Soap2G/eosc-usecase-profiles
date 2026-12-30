"""Build the Node-facing workbook (.xlsx) from the repository data.

Tabs: README, UC_Profiles and Node_Technologies (the tabs a Node fills), Vocab (WG-owned lists), Summary (formulas only).
The workbook opens in Excel, Numbers and Google Sheets. Every number in Summary is a formula.
"""
from datetime import datetime
from pathlib import Path
import re
import zipfile

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

MAX_UC = 200          # rows reserved in UC_Profiles
MATRIX_UC = 24        # use case columns in the technology matrix
FIRST = 3             # first data row in UC_Profiles (row 1 = block band, row 2 = headers)
LAST = FIRST + MAX_UC - 1
TYPES = ["Scientific", "Technical", "Training", "Training/Technical"]
OPENNESS = ["Open", "Registered", "Restricted", "Sensitive"]
VOLUME = ["GB", "TB", "PB", "TBD"]
MODE = ["Interactive", "Batch", "Both"]
CONFIDENCE = ["Doc", "Mixed", "To verify"]
OFFERED_BY = ["node", "user"]
CAT_STATUS = ["Planned", "In-progress", "Completed", "To check"]
FEDERATION = ["yes", "users", "indirect", "possibly", "no"]  # = enum in schema/node.schema.json
NODE_CONF = ["D", "V"]
NODE_TECH_HEADERS = ["Node", "Technology", "Technology name", "Role", "Federation facing", "Confidence"]
NODE_TECH_HINTS = [
    "Node short name. Must equal the folder name in the repo, in lower case.",
    "Technology ID from the Vocab tab.",
    "Filled by a formula from the Vocab tab. Not read on import.",
    "What the technology does at this Node.",
    "Does a partner Node or a federated user meet it? users = only end users, through a web UI.",
    "D = stated. V = to verify. This is the Node baseline: it can differ from the use case rows.",
]
MAX_NODE_TECH = 200   # rows reserved in Node_Technologies

BLOCKS = {"Identity": "1F4E79", "Description": "2E7D32", "Federation": "B45F06", "Hidden by default": "7F7F7F", "Node use": "5B2C83"}
LIGHT = {"Identity": "DDEBF7", "Description": "E2F0D9", "Federation": "FCE5CD", "Hidden by default": "EDEDED", "Node use": "E8DAF0"}

# header, block, width, getter(uc) -> value, hint, validation key
def _join(x):
    return ", ".join(x) if x else ""


def _dnotes(u):
    d = u.get("data", {})
    parts = [f"{k}: {d[f'{k}_note']}" for k in ("openness", "volume", "access") if d.get(f"{k}_note")]
    return ". ".join(parts)


COLS = [
    ("Node", "Identity", 9, lambda u: u["node"], "Node short name. Must equal the folder name in the repo, in lower case.", None),
    ("UC ID", "Identity", 11, lambda u: u["id"], "<Node>-UC<n>. One row per use case.", None),
    ("Gravity ID", "Identity", 11, lambda u: u.get("gravity_id", ""), "Identifier in the EOSC Gravity collection, when known.", None),
    ("Title", "Identity", 34, lambda u: u["title"], "As in the Gravity template or the public catalogue.", None),
    ("Type", "Identity", 16, lambda u: u["type"], "Gravity classification.", "type"),
    ("Coordinator", "Identity", 16, lambda u: u.get("coordinator", ""), "Person or project that leads the use case.", None),
    ("Lead Node", "Identity", 10, lambda u: u.get("lead_node", ""), "Node that owns the use case.", None),
    ("Catalogue link", "Identity", 22, lambda u: u.get("catalogue", {}).get("url", ""), "Page on eosc.eu, if the use case is published there.", None),
    ("Primary WG theme", "Description", 22, lambda u: u["themes"]["primary"], "Pick from the list. The list is in the Vocab tab.", "theme"),
    ("Secondary WG theme", "Description", 22, lambda u: u["themes"].get("secondary", ""), "Optional. Same list.", "theme"),
    ("Target users", "Description", 28, lambda u: u.get("target_users", ""), "Who uses it.", None),
    ("Data openness", "Description", 13, lambda u: u.get("data", {}).get("openness", ""), "Access conditions of the data. Put qualifiers in 'Data notes'.", "openness"),
    ("Data volume", "Description", 10, lambda u: u.get("data", {}).get("volume", ""), "Order of magnitude of the total. Use TBD if unknown.", "volume"),
    ("Data access", "Description", 16, lambda u: _join(u.get("data", {}).get("access")), "How data reaches compute. One or more of: stream, stage-in, replicate, none. Separate with commas. Empty = not stated.", None),
    ("Data sources and location", "Description", 30, lambda u: u.get("data", {}).get("sources", ""), "Where the data lives (Node, storage system).", None),
    ("Data notes", "Description", 30, _dnotes, "Qualifiers for openness, volume and access, in your own words.", None),
    ("Compute profile", "Description", 28, lambda u: u.get("compute", {}).get("profile", ""), "CPU, I/O, memory, GPU, scale.", None),
    ("Orchestration and workflow language", "Description", 26, lambda u: u.get("compute", {}).get("orchestration", ""), "What drives execution.", None),
    ("Software environment", "Description", 16, lambda u: _join(u.get("compute", {}).get("software_env")), "How software is delivered. One or more of: containers, cvmfs, modules, other. Separate with commas.", None),
    ("Compute notes", "Description", 24, lambda u: u.get("compute", {}).get("software_env_note", ""), "Qualifiers, in your own words.", None),
    ("Interactive / batch", "Description", 11, lambda u: u.get("compute", {}).get("mode", ""), "Usage mode.", "mode"),
    ("Patterns (now)", "Federation", 12, lambda u: _join(u["patterns"]["now"]), "IDs from the Vocab tab (P1 ...), separated by commas. Only 'now' is counted.", None),
    ("Patterns (later)", "Federation", 12, lambda u: _join(u["patterns"].get("later")), "Planned or potential future patterns. Not counted.", None),
    ("Requirements (now)", "Federation", 20, lambda u: _join(u["requirements"]["now"]), "IDs from the Vocab tab (R01 ...), separated by commas. Only 'now' is counted.", None),
    ("Requirements (later)", "Federation", 14, lambda u: _join(u["requirements"].get("later")), "Planned or potential future requirements. Not counted.", None),
    ("Technologies (D)", "Federation", 22, lambda u: _join(t["id"] for t in u["technologies"] if t["confidence"] == "D"), "IDs (T01 ...) of technologies that the use case text or the catalogue STATES.", None),
    ("Technologies (V)", "Federation", 22, lambda u: _join(t["id"] for t in u["technologies"] if t["confidence"] == "V"), "IDs of technologies that you EXPECT but did not confirm. They become questions.", None),
    ("What crosses the Node boundary", "Federation", 34, lambda u: u.get("crosses_boundary", ""), "Identity, jobs, data, metadata, results.", None),
    ("Implementation status", "Federation", 28, lambda u: u.get("implementation_status", ""), "What runs today.", None),
    ("Gaps and open points", "Federation", 34, lambda u: "; ".join(u.get("gaps", [])), "What the text does not say. Separate items with a semicolon. Each item is one open point.", None),
    ("Confidence", "Federation", 11, lambda u: u["confidence"], "Doc = all stated. Mixed = some to verify. To verify = mostly expected.", "confidence"),
    ("Catalogue status", "Hidden by default", 12, lambda u: u.get("catalogue", {}).get("status", ""), "Status on eosc.eu.", "cat_status"),
    ("Nodes involved (UC text)", "Hidden by default", 20, lambda u: u.get("nodes_uc_text", ""), "Nodes named in your own description.", None),
    ("Nodes involved (catalogue)", "Hidden by default", 20, lambda u: u.get("catalogue", {}).get("nodes", ""), "Nodes shown on eosc.eu.", None),
    ("Catalogue note", "Hidden by default", 24, lambda u: u.get("catalogue", {}).get("note", ""), "A mismatch or qualifier.", None),
    ("Nodes used", "Node use", 34, lambda u: "; ".join(f"{n['node']}: {_join(n['for'])}" for n in u.get("node_use", [])), "Nodes this use case uses, and for what (storage, compute). Example: Italy: storage, compute; Poland: storage", None),
    ("Offered by", "Node use", 11, lambda u: u.get("offered_by", ""), "node = the lead Node offers the use case and its resources. user = a user or project offers it. Empty = not stated.", "offered_by"),
]
COL = {c[0]: L(i) for i, c in enumerate(COLS, 1)}


def rng(name):
    return f"UC_Profiles!${COL[name]}${FIRST}:${COL[name]}${LAST}"


STAMP = datetime(2026, 12, 21, 15, 0, 0)  # presented at the WG meeting of 21 Dec 2026
_STAMP_W3C = STAMP.strftime("%Y-%m-%dT%H:%M:%SZ")
# openpyxl overwrites the modified timestamp with datetime.now() at save time
_MODIFIED = re.compile(rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)")


def save(wb, out):
    """Save with fixed document properties and zip timestamps, so two runs give identical bytes."""
    wb.properties.creator = wb.properties.lastModifiedBy = "ucprofile"
    wb.properties.created = wb.properties.modified = STAMP
    wb.save(out)
    tmp = Path(str(out) + ".tmp")
    with zipfile.ZipFile(out) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            zi = zipfile.ZipInfo(info.filename, date_time=STAMP.timetuple()[:6])
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = info.external_attr
            data = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                data = _MODIFIED.sub(rb"\g<1>" + _STAMP_W3C.encode() + rb"\g<2>", data)
            dst.writestr(zi, data)
    tmp.replace(out)


def build(vocab, ucs, nodes, out):
    """ucs = [] gives a blank template: same tabs, dropdowns, vocabulary and formulas, no rows."""
    wb = Workbook()
    readme = wb.active
    readme.title = "README"
    prof = wb.create_sheet("UC_Profiles")
    ntech = wb.create_sheet("Node_Technologies")
    voc = wb.create_sheet("Vocab")
    summ = wb.create_sheet("Summary")
    bold = Font(bold=True)
    thin = Side(style="thin", color="BFBFBF")

    # ---- Vocab --------------------------------------------------------------------------
    heads = ["ID", "Kind", "Name", "Layer", "Definition or interface", "What a partner Node needs / candidate standards", "Notes"]
    voc.append(heads)
    rows = []
    for i, t in enumerate(vocab["themes"], 1):
        rows.append((f"TH{i}", "Theme", t, "", "", "", ""))
    for t in vocab["technologies"]:
        rows.append((t["id"], "Technology", t["name"], t["layer"], t.get("interface", ""), t.get("partner_needs", ""), t.get("notes", "")))
    for p in vocab["patterns"]:
        rows.append((p["id"], "Pattern", p["name"], "", p["description"], p.get("partner_capabilities", ""), p.get("notes", "")))
    for r in vocab["requirements"]:
        rows.append((r["id"], "Requirement", r["requirement"], r["layer"], "", r.get("candidate_standards", ""), r.get("notes", "")))
    pos = {}
    for k, row in enumerate(rows, 2):
        voc.append(row)
        pos.setdefault(row[1], []).append(k)
    for c, w in zip("ABCDEFG", (7, 12, 52, 24, 44, 52, 40)):
        voc.column_dimensions[c].width = w
    for c in voc[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="404040")
    voc.freeze_panes = "A2"
    voc.auto_filter.ref = f"A1:G{len(rows) + 1}"
    for row in voc.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    th0, th1 = pos["Theme"][0], pos["Theme"][-1]

    # ---- Node_Technologies: the Node baseline (data/<node>/node.yaml), independent of any use case ----
    first_t, last_t = pos["Technology"][0], pos["Technology"][-1]
    for i, (h, hint) in enumerate(zip(NODE_TECH_HEADERS, NODE_TECH_HINTS), 1):
        c = ntech.cell(row=1, column=i, value=h)
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=BLOCKS["Federation"])
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.comment = Comment(hint, "ucprofile")
    for c, w in zip("ABCDEF", (9, 12, 36, 60, 18, 12)):
        ntech.column_dimensions[c].width = w
    rows_nt = [(doc["node"], t) for _p, doc in sorted(nodes.items()) for t in doc["technologies"]]
    for r, (node_name, t) in enumerate(rows_nt, 2):
        for col, v in ((1, node_name), (2, t["tech"]), (4, t.get("role")), (5, t.get("federation_facing")), (6, t["confidence"])):
            ntech.cell(row=r, column=col, value=v or None).alignment = Alignment(wrap_text=True, vertical="top")
    for r in range(2, MAX_NODE_TECH + 2):
        ntech.cell(row=r, column=3, value=f'=IFERROR(VLOOKUP($B{r},Vocab!$A:$C,3,FALSE),"")')
    for col, formula in (("B", f"=Vocab!$A${first_t}:$A${last_t}"),
                         ("E", '"' + ",".join(FEDERATION) + '"'), ("F", '"' + ",".join(NODE_CONF) + '"')):
        v = DataValidation(type="list", formula1=formula, allow_blank=True, showErrorMessage=True,
                           errorTitle="Value not in list", error="Pick a value from the list.")
        ntech.add_data_validation(v)
        v.add(f"{col}2:{col}{MAX_NODE_TECH + 1}")
    ntech.freeze_panes = "A2"

    # ---- UC_Profiles ----------------------------------------------------------------------
    blocks = {}
    for i, (h, b, w, _, hint, _v) in enumerate(COLS, 1):
        blocks.setdefault(b, []).append(i)
        c = prof.cell(row=2, column=i, value=h)
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=BLOCKS[b])
        c.alignment = Alignment(wrap_text=True, vertical="center")
        c.comment = Comment(hint, "ucprofile")
        prof.column_dimensions[L(i)].width = w
    for b, idx in blocks.items():
        c = prof.cell(row=1, column=idx[0], value=b)
        prof.merge_cells(start_row=1, start_column=idx[0], end_row=1, end_column=idx[-1])
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor=BLOCKS[b])
        for i in idx:
            prof.cell(row=1, column=i).fill = PatternFill("solid", fgColor=BLOCKS[b])
            for r in range(FIRST, LAST + 1):
                prof.cell(row=r, column=i).fill = PatternFill("solid", fgColor=LIGHT[b]) if False else PatternFill()
    prof.row_dimensions[2].height = 42
    for r, u in enumerate(ucs, FIRST):
        for i, col in enumerate(COLS, 1):
            v = col[3](u)
            c = prof.cell(row=r, column=i, value=v or None)
            c.alignment = Alignment(wrap_text=True, vertical="top")
    for i, col in enumerate(COLS, 1):  # light tint on the first data column of each block edge only: keep sheet clean
        pass
    prof.freeze_panes = f"C{FIRST}"
    for name in ("Catalogue status", "Nodes involved (UC text)", "Nodes involved (catalogue)", "Catalogue note"):
        prof.column_dimensions[COL[name]].hidden = True

    def dv(key, formula):
        v = DataValidation(type="list", formula1=formula, allow_blank=True, showErrorMessage=True,
                           errorTitle="Value not in list", error="Pick a value from the list. Put qualifiers in the notes column.")
        prof.add_data_validation(v)
        for name, _b, _w, _g, _h, k in COLS:
            if k == key:
                v.add(f"{COL[name]}{FIRST}:{COL[name]}{LAST}")
    dv("type", '"' + ",".join(TYPES) + '"')
    dv("theme", f"=Vocab!$C${th0}:$C${th1}")
    dv("openness", '"' + ",".join(OPENNESS) + '"')
    dv("volume", '"' + ",".join(VOLUME) + '"')
    dv("mode", '"' + ",".join(MODE) + '"')
    dv("confidence", '"' + ",".join(CONFIDENCE) + '"')
    dv("cat_status", '"' + ",".join(CAT_STATUS) + '"')
    dv("offered_by", '"' + ",".join(OFFERED_BY) + '"')
    # an ID typed in a list column that is not in Vocab turns the cell red
    idr = f"Vocab!$A$2:$A${len(rows) + 1}"
    for name in ("Patterns (now)", "Patterns (later)", "Requirements (now)", "Requirements (later)", "Technologies (D)", "Technologies (V)"):
        c = COL[name]
        f = (f'AND({c}{FIRST}<>"",SUMPRODUCT(--(ISNUMBER(SEARCH(","&{idr}&",",","&SUBSTITUTE({c}{FIRST}," ","")&",")))) '
             f'<>LEN(SUBSTITUTE({c}{FIRST}," ",""))-LEN(SUBSTITUTE(SUBSTITUTE({c}{FIRST}," ",""),",",""))+1)')
        prof.conditional_formatting.add(f"{c}{FIRST}:{c}{LAST}", FormulaRule(formula=[f], fill=PatternFill("solid", bgColor="F4B6B6", fgColor="F4B6B6")))
    prof.sheet_view.zoomScale = 90

    # ---- Summary ----------------------------------------------------------------------------
    uc_id, node = rng("UC ID"), rng("Node")
    s = summ
    s["A1"] = "Summary (formulas only: do not type here)"; s["A1"].font = Font(bold=True, size=14)
    s["A2"] = "Use cases"; s["B2"] = f"=COUNTA({uc_id})"
    s["A3"] = "Nodes"; s["B3"] = f'=SUMPRODUCT(({node}<>"")/COUNTIF({node},{node}&""))'
    s["A4"] = ("Counts describe the use cases in this sheet only. They are not a ranking. With one Node they show how that Node works: "
               "read '# Nodes' next to each count.")
    s["A4"].alignment = Alignment(wrap_text=True, vertical="top"); s.merge_cells("A4:G4"); s.row_dimensions[4].height = 34

    def section(row, title, heads):
        s.cell(row=row, column=1, value=title).font = Font(bold=True, size=12)
        for i, h in enumerate(heads, 1):
            c = s.cell(row=row + 1, column=i, value=h)
            c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="404040")
            c.alignment = Alignment(wrap_text=True)
        return row + 2

    def vref(col, k):
        return f"=Vocab!{col}{k}"

    def count(col_range, id_cell):
        return f'COUNTIF({col_range},"*"&{id_cell}&"*")'

    r = section(6, "Requirements", ["ID", "Requirement", "Layer", "# UCs (now)", "# UCs (later)", "# Nodes"])
    for k in pos["Requirement"]:
        s.cell(row=r, column=1, value=vref("A", k)); s.cell(row=r, column=2, value=vref("C", k)); s.cell(row=r, column=3, value=vref("D", k))
        s.cell(row=r, column=4, value="=" + count(rng("Requirements (now)"), f"$A{r}"))
        s.cell(row=r, column=5, value="=" + count(rng("Requirements (later)"), f"$A{r}"))
        m = f'--ISNUMBER(SEARCH($A{r},{rng("Requirements (now)")}))'
        s.cell(row=r, column=6, value=f'=SUMPRODUCT({m}/(COUNTIFS({node},{node},{rng("Requirements (now)")},"*"&$A{r}&"*")+1-{m}))')
        r += 1
    r = section(r + 1, "Cross-Node patterns", ["ID", "Name", "", "# UCs (now)", "# UCs (later)"])
    for k in pos["Pattern"]:
        s.cell(row=r, column=1, value=vref("A", k)); s.cell(row=r, column=2, value=vref("C", k))
        s.cell(row=r, column=4, value="=" + count(rng("Patterns (now)"), f"$A{r}"))
        s.cell(row=r, column=5, value="=" + count(rng("Patterns (later)"), f"$A{r}"))
        r += 1
    r = section(r + 1, "WG themes", ["Theme", "", "", "# UCs (primary)", "# UCs (primary or secondary)"])
    for k in pos["Theme"]:
        s.cell(row=r, column=1, value=vref("C", k))
        s.cell(row=r, column=4, value=f'=COUNTIF({rng("Primary WG theme")},$A{r})')
        s.cell(row=r, column=5, value=f'=D{r}+COUNTIF({rng("Secondary WG theme")},$A{r})-COUNTIFS({rng("Primary WG theme")},$A{r},{rng("Secondary WG theme")},$A{r})')
        r += 1
    mh = ["ID", "Technology", "Layer", "# UCs (D)", "# UCs (D or V)"] + [""] * MATRIX_UC
    r = section(r + 1, "Technologies (D = stated, V = to verify)", mh)
    hdr = r - 1
    for j in range(MATRIX_UC):
        c = s.cell(row=hdr, column=6 + j, value=f'=IFERROR(INDEX({uc_id},{j + 1})&"","")')
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="404040")
        c.alignment = Alignment(text_rotation=90)
    for k in pos["Technology"]:
        s.cell(row=r, column=1, value=vref("A", k)); s.cell(row=r, column=2, value=vref("C", k)); s.cell(row=r, column=3, value=vref("D", k))
        s.cell(row=r, column=4, value="=" + count(rng("Technologies (D)"), f"$A{r}"))
        s.cell(row=r, column=5, value=f'=D{r}+' + count(rng("Technologies (V)"), f"$A{r}"))
        for j in range(MATRIX_UC):
            d, v = f'INDEX({rng("Technologies (D)")},{j + 1})', f'INDEX({rng("Technologies (V)")},{j + 1})'
            s.cell(row=r, column=6 + j, value=f'=IF({L(6 + j)}${hdr}="","",IF(ISNUMBER(SEARCH($A{r},{d})),"D",IF(ISNUMBER(SEARCH($A{r},{v})),"V","")))')
        r += 1
    r = section(r + 1, "Open points per use case (each one is a question for the coordinator)",
                ["UC ID", "Coordinator", "", "# gaps", "# technologies to verify (V)", "Storage stated?", "Data volume TBD?"])
    layer = f"Vocab!$D${first_t}:$D${last_t}"; ids = f"Vocab!$A${first_t}:$A${last_t}"
    for j in range(MATRIX_UC):
        i = j + 1
        s.cell(row=r, column=1, value=f'=IFERROR(INDEX({uc_id},{i})&"","")')
        s.cell(row=r, column=2, value=f'=IF($A{r}="","",INDEX({rng("Coordinator")},{i})&"")')
        g = f'INDEX({rng("Gaps and open points")},{i})&""'
        s.cell(row=r, column=4, value=f'=IF($A{r}="","",IF(LEN({g})=0,0,LEN({g})-LEN(SUBSTITUTE({g},";",""))+1))')
        v = f'INDEX({rng("Technologies (V)")},{i})&""'
        s.cell(row=r, column=5, value=f'=IF($A{r}="","",IF(LEN({v})=0,0,LEN(SUBSTITUTE({v}," ",""))-LEN(SUBSTITUTE(SUBSTITUTE({v}," ",""),",",""))+1))')
        d = f'INDEX({rng("Technologies (D)")},{i})&""'
        stor = (f'SUMPRODUCT(ISNUMBER(SEARCH({ids},{d}))*(({layer}="Storage")+({layer}="Data access protocol")+({layer}="Data access and transfer")))')
        s.cell(row=r, column=6, value=f'=IF($A{r}="","",IF({stor}>0,"yes","NO: ask"))')
        s.cell(row=r, column=7, value=f'=IF($A{r}="","",IF(OR(INDEX({rng("Data volume")},{i})="",INDEX({rng("Data volume")},{i})="TBD"),"yes: ask","no"))')
        r += 1
    for c, w in zip("ABCDE", (9, 46, 24, 12, 14)):
        s.column_dimensions[c].width = w
    s.column_dimensions["A"].width = 14
    s.column_dimensions["F"].width = 14; s.column_dimensions["G"].width = 14
    for j in range(MATRIX_UC):
        s.column_dimensions[L(6 + j)].width = max(s.column_dimensions[L(6 + j)].width or 0, 5) if j > 1 else 14
    s.freeze_panes = "A6"

    # ---- README -------------------------------------------------------------------------------
    lines = [
        ("EOSC use case profiles: Node template", "h"),
        ("A starting point, not a standard. Not endorsed by the WG or by EOSC Gravity. Adapt it: change columns and vocabulary to fit your Node, and tell us what you changed. Source and issues: https://github.com/Soap2G/eosc-usecase-profiles", ""),
        ("", ""),
        ("Purpose", "b"),
        ("Each Node records the use cases it hosts, the technologies under them, and what has to cross the Node boundary. The aim is to see which capabilities recur, so the WG can derive a minimal interoperability profile. We need technologies (identity, workload submission, containers, storage, data access), not end-user applications.", ""),
        ("", ""),
        ("How to add your Node (4 steps)", "b"),
        ("1. Go to UC_Profiles. Add one row per use case below the last row. Do not change the headers or insert columns.", ""),
        ("2. Fill only what the use case text or the public catalogue STATES. Leave a cell empty if you do not know. Do not guess. Use the dropdowns. Put any qualifier in a Notes column.", ""),
        ("3. For technologies, patterns and requirements, type the IDs from the Vocab tab, separated by commas (for example T01, T03). A red cell means an ID is not in Vocab.", ""),
        ("4. Read the Summary tab. Its 'Open points' list is the list of questions for your coordinators. It shrinks when you fill the gaps.", ""),
        ("", ""),
        ("Tabs", "b"),
        ("UC_Profiles and Node_Technologies: the tabs that Nodes fill. Node_Technologies is the Node baseline (what the Node runs, with its role, who meets it and D/V), independent of the use cases. UC_Profiles colours: blue = identity, green = description, orange = federation. Grey columns are hidden by default (catalogue details): unhide them if you need them.", ""),
        ("Vocab: the shared lists (themes, technologies, patterns, requirements). The WG owns them. If nothing fits, do not use free text: ask the WG to add an entry, and tell us the missing item in 'Gaps and open points'.", ""),
        ("Summary: formulas only. Counts, the technology matrix (first 24 use cases) and the open points. Do not type here.", ""),
        ("", ""),
        ("Rules", "b"),
        ("D / V: D = stated in the use case text or the public catalogue. V = expected, to verify with the coordinator. The two have separate columns.", ""),
        ("now / later: 'now' = the use case does it, or plans it as described. 'later' = a stated future or potential step. Only 'now' is counted in Summary.", ""),
        ("Confidence: Doc = everything is stated. Mixed = some items are to verify. To verify = mostly expected.", ""),
        ("Counts are a sample, not a ranking: they reflect the Nodes that filled rows. Read '# Nodes' next to each count. They update by themselves when rows are added.", ""),
        ("", ""),
        ("Limits of this sheet", "b"),
        ("The sheet holds up to 200 use cases. The technology matrix shows the first 24. The repository has a checker (ucprofile validate) that is stricter than the dropdowns, and it creates the same tables from YAML files.", ""),
    ]
    for r, (t, k) in enumerate(lines, 1):
        c = readme.cell(row=r, column=1, value=t)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        if k == "h":
            c.font = Font(bold=True, size=16)
        elif k == "b":
            c.font = Font(bold=True, size=12)
    readme.column_dimensions["A"].width = 120
    save(wb, out)
