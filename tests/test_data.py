"""The CERN rows are the gold set. Expected numbers are copied from the worked-example sheet
(Google Sheet, 12 Dec 2026 draft). Two known differences are listed and explained below."""
import shutil
from pathlib import Path

import pytest
import yaml

from ucprofile import derive, model

ROOT = Path(__file__).resolve().parent.parent

# tech -> (# UCs D or V, # UCs D)
SHEET_TECH = {
    "T01": (8, 6), "T02": (5, 0), "T03": (8, 8), "T04": (1, 1), "T05": (1, 1), "T06": (1, 0),
    "T07": (7, 6), "T08": (7, 0), "T09": (4, 0), "T10": (3, 3), "T11": (4, 0), "T12": (4, 0),
    "T13": (4, 0), "T14": (2, 0), "T15": (1, 1), "T16": (1, 0), "T17": (1, 1), "T18": (4, 4),
    "T19": (8, 7), "T20": (3, 3), "T21": (7, 6), "T22": (1, 1), "T23": (2, 1),
}
# The sheet counts a "later" use as a use. The repo counts only "now", so R02 and R05 are lower.
SHEET_REQ = {"R01": 8, "R02": 6, "R03": 6, "R04": 3, "R05": 7, "R06": 3, "R07": 1, "R08": 5, "R09": 6,
             "R10": 8, "R11": 2, "R12": 1, "R13": 2, "R14": 1, "R15": 4, "R16": 1, "R17": 3, "R18": 1}
REQ_LATER_DIFF = {"R02": 1, "R05": 1}  # UC1 lists both as 'later'
SHEET_PATTERNS = {"P1": 3, "P2": 4, "P3": 3, "P4": 1, "P5": 4, "P6": 1, "P7": 1}  # now + later


@pytest.fixture(scope="module")
def loaded():
    vocab, ucs, _ = model.load(ROOT)
    return vocab, sorted(ucs.values(), key=lambda u: u["id"])


def test_repo_data_is_valid():
    assert model.validate(ROOT) == []


def test_technology_counts_match_sheet(loaded):
    rows = {r["Tech ID"]: (r["# UCs (D or V)"], r["# UCs (D)"]) for r in derive.tech_matrix(*loaded)}
    assert rows == SHEET_TECH


def test_requirement_counts_match_sheet_except_later(loaded):
    rows = {r["Req ID"]: r for r in derive.requirements(*loaded)}
    for rid, count in SHEET_REQ.items():
        assert rows[rid]["# UCs (now)"] == count - REQ_LATER_DIFF.get(rid, 0), rid
        assert rows[rid]["# UCs (now)"] + rows[rid]["# UCs (later)"] == count, rid


def test_pattern_counts_match_sheet(loaded):
    rows = {r["Pattern"]: r["# UCs (now)"] + r["# UCs (later)"] for r in derive.patterns(*loaded)}
    assert rows == SHEET_PATTERNS


def test_theme_counts_match_sheet(loaded):
    rows = {r["WG theme"]: (r["# UCs (primary)"], r["# UCs (primary or secondary)"]) for r in derive.themes(*loaded)}
    assert rows == {"Data management / movement": (1, 2), "Workflow management": (5, 8), "HPC": (0, 3),
                    "ML workflows": (0, 0), "Other (not storage/compute)": (1, 1),
                    "Controlled and sensitive data": (1, 1), "Reproducibility and provenance": (0, 1)}


def test_storage_question_only_where_storage_is_not_stated(loaded):
    asked = {q["UC"] for q in derive.questions(*loaded) if q["Kind"] == "storage"}
    assert asked == {f"CERN-UC{n}" for n in range(1, 8)}  # the sheet: missing from 7 of 8 texts


# --- failure cases: copy the repo data and break it ---------------------------------------------
@pytest.fixture
def copy(tmp_path):
    for d in ("schema", "vocab", "data"):
        shutil.copytree(ROOT / d, tmp_path / d)
    return tmp_path


def _edit(path, fn):
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def test_unknown_requirement_is_rejected(copy):
    _edit(copy / "data/cern/CERN-UC1.yaml", lambda d: d["requirements"]["now"].append("R99"))
    assert any("unknown requirement 'R99'" in e for e in model.validate(copy))


def test_value_outside_controlled_list_is_rejected(copy):
    _edit(copy / "data/cern/CERN-UC1.yaml", lambda d: d["data"].update(openness="Open (demonstrator)"))
    assert any("data/openness" in e for e in model.validate(copy))


def test_id_must_match_file_name(copy):
    _edit(copy / "data/cern/CERN-UC1.yaml", lambda d: d.update(id="CERN-UC9"))
    assert any("differs from the file name" in e for e in model.validate(copy))


def test_now_and_later_must_not_overlap(copy):
    _edit(copy / "data/cern/CERN-UC1.yaml", lambda d: d["patterns"].update(later=["P1"]))
    assert any("both 'now' and 'later'" in e for e in model.validate(copy))


def test_unknown_field_is_rejected(copy):
    _edit(copy / "data/cern/CERN-UC1.yaml", lambda d: d.update(colour="blue"))
    assert any("colour" in e for e in model.validate(copy))


def test_export_template_builds_five_tabs(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from ucprofile import cli
    out = tmp_path / "t.xlsx"
    assert cli.main(["--root", str(ROOT), "export-template", "--out", str(out)]) == 0
    wb = openpyxl.load_workbook(out)
    assert wb.sheetnames == ["README", "UC_Profiles", "Node_Technologies", "Vocab", "Summary"]
    assert wb["UC_Profiles"]["B3"].value == "CERN-UC1" and wb["UC_Profiles"]["B10"].value == "CERN-UC8"


def test_blank_template_has_no_rows(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from ucprofile import cli
    out = tmp_path / "blank.xlsx"
    assert cli.main(["--root", str(ROOT), "export-template", "--empty", "--out", str(out)]) == 0
    ws = openpyxl.load_workbook(out)["UC_Profiles"]
    assert ws["B2"].value == "UC ID" and ws["B3"].value is None


def test_node_use_must_name_a_known_node(copy):
    _edit(copy / "data/cern/CERN-UC1.yaml", lambda d: d.update(node_use=[{"node": "Atlantis", "for": ["storage"]}]))
    assert any("node.yaml for 'Atlantis'" in e for e in model.validate(copy))
