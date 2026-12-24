"""Task 2 of the plan: importer and exporter. Acceptance: round trip without loss,
same output on two runs. The CERN example workbook lives at examples/ucprofile-cern-example.xlsx."""
import json
import shutil
from pathlib import Path

import pytest
import yaml

from ucprofile import cli, derive, model

ROOT = Path(__file__).resolve().parent.parent
WORKBOOK = ROOT / "examples/ucprofile-cern-example.xlsx"


def _load_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _gold():
    return {p: _load_yaml(p) for p in sorted((ROOT / "data/cern").glob("CERN-*.yaml"))}


@pytest.fixture(scope="module")
def exported(tmp_path_factory):
    openpyxl = pytest.importorskip("openpyxl")
    out = tmp_path_factory.mktemp("export") / "cern.xlsx"
    assert cli.main(["--root", str(ROOT), "export", "--out", str(out)]) == 0
    return out


def test_export_is_byte_identical_on_two_runs(exported, tmp_path):
    out = tmp_path / "again.xlsx"
    assert cli.main(["--root", str(ROOT), "export", "--out", str(out)]) == 0
    assert exported.read_bytes() == out.read_bytes()


def _assert_same_as_repo(out):
    """Every file in data/cern comes back byte for byte: the 8 use cases and node.yaml."""
    files = sorted((ROOT / "data/cern").glob("*.yaml"))
    assert len(files) == 9
    for path in files:
        assert (out / "cern" / path.name).read_text(encoding="utf-8") == path.read_text(encoding="utf-8"), path.name


def test_round_trip_export_import(exported, tmp_path):
    out = tmp_path / "data"
    assert cli.main(["--root", str(ROOT), "import", "--workbook", str(exported), "--out", str(out)]) == 0
    _assert_same_as_repo(out)


def test_committed_example_workbook_round_trips(tmp_path):
    pytest.importorskip("openpyxl")
    assert WORKBOOK.exists(), "examples/ucprofile-cern-example.xlsx is missing: run 'ucprofile export --out examples/ucprofile-cern-example.xlsx'"
    out = tmp_path / "data"
    assert cli.main(["--root", str(ROOT), "import", "--workbook", str(WORKBOOK), "--out", str(out)]) == 0
    _assert_same_as_repo(out)


def test_node_baseline_is_kept_apart_from_the_use_cases(exported, tmp_path):
    out = tmp_path / "data"
    assert cli.main(["--root", str(ROOT), "import", "--workbook", str(exported), "--out", str(out)]) == 0
    node = {t["tech"]: t for t in _load_yaml(out / "cern/node.yaml")["technologies"]}
    assert len(node) == 22 and "T22" not in node and node["T02"]["confidence"] == "D"
    uc_techs = {t["id"]: t["confidence"] for t in _load_yaml(out / "cern/CERN-UC8.yaml")["technologies"]}
    assert "T22" in uc_techs


def test_template_lists_equal_the_schema_enums():
    from ucprofile import template
    props = json.loads((ROOT / "schema/node.schema.json").read_text())["properties"]["technologies"]["items"]["properties"]
    assert template.FEDERATION == props["federation_facing"]["enum"]
    assert template.NODE_CONF == props["confidence"]["enum"]


def _modified(tmp_path, change):
    openpyxl = pytest.importorskip("openpyxl")
    wb = openpyxl.load_workbook(WORKBOOK)
    change(wb)
    path = tmp_path / "changed.xlsx"
    wb.save(path)
    return path


def _import(path, out):
    return cli.main(["--root", str(ROOT), "import", "--workbook", str(path), "--out", str(out)])


def _uc_cell(wb, header, row=3):
    from ucprofile import template
    return wb["UC_Profiles"][f"{template.COL[header]}{row}"]


@pytest.mark.parametrize("change", [
    lambda wb: setattr(_uc_cell(wb, "Title"), "value", None),                   # schema error
    lambda wb: setattr(_uc_cell(wb, "Node"), "value", "../../escaped"),         # path traversal
    lambda wb: setattr(_uc_cell(wb, "Data notes"), "value", "Embargo of 2 years"),  # note that cannot be stored
    lambda wb: setattr(_uc_cell(wb, "UC ID", 4), "value", "CERN-UC1"),          # duplicate id
    lambda wb: setattr(_uc_cell(wb, "UC ID", 4), "value", None),                # data but no id
    lambda wb: setattr(wb["Node_Technologies"]["B2"], "value", "T99"),          # unknown technology
    lambda wb: setattr(wb["Node_Technologies"]["E2"], "value", "Yes"),          # not in the enum
    lambda wb: setattr(wb["Node_Technologies"]["A2"], "value", None),           # technology without Node
])
def test_import_writes_nothing_when_something_is_wrong(tmp_path, change):
    out = tmp_path / "data"
    assert _import(_modified(tmp_path, change), out) == 1
    assert not out.exists()
    assert not (tmp_path.parent / "escaped").exists()


def test_import_without_node_tab_leaves_node_yaml_alone(tmp_path, capsys):
    path = _modified(tmp_path, lambda wb: wb.remove(wb["Node_Technologies"]))
    out = tmp_path / "data"
    (out / "cern").mkdir(parents=True)
    (out / "cern/node.yaml").write_text("keep: me\n")
    assert _import(path, out) == 0
    assert (out / "cern/node.yaml").read_text() == "keep: me\n"
    assert len(list((out / "cern").glob("CERN-UC*.yaml"))) == 8
    assert "node.yaml not changed" in capsys.readouterr().err


def test_second_node_goes_to_its_own_folder(tmp_path):
    def add(wb):
        uc, nt = wb["UC_Profiles"], wb["Node_Technologies"]
        for col in range(1, uc.max_column + 1):  # copy row 3 as a use case of Node TEST
            uc.cell(row=11, column=col, value=uc.cell(row=3, column=col).value)
        uc["A11"], uc["B11"] = "TEST", "TEST-UC1"
        row = nt.max_row + 1
        for c, v in zip("ABDEF", ("TEST", "T01", "Login", "yes", "D")):
            nt[f"{c}{row}"] = v
    out = tmp_path / "data"
    assert _import(_modified(tmp_path, add), out) == 0
    assert (out / "test/TEST-UC1.yaml").exists() and (out / "test/node.yaml").exists()
    _assert_same_as_repo(out)


def test_blank_template_has_the_node_tab_and_no_rows(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    blank = tmp_path / "blank.xlsx"
    assert cli.main(["--root", str(ROOT), "export-template", "--empty", "--out", str(blank)]) == 0
    ws = openpyxl.load_workbook(blank)["Node_Technologies"]
    assert [c.value for c in ws[1]] == ["Node", "Technology", "Technology name", "Role", "Federation facing", "Confidence"]
    assert ws["A2"].value is None and len(ws.data_validations.dataValidation) == 3


def test_imported_data_passes_validation(tmp_path):
    pytest.importorskip("openpyxl")
    copy = tmp_path / "repo"
    for d in ("schema", "vocab", "data"):
        shutil.copytree(ROOT / d, copy / d)
    assert cli.main(["--root", str(copy), "import", "--workbook", str(WORKBOOK), "--out", str(copy / "data")]) == 0
    assert model.validate(copy) == []


@pytest.fixture(scope="module")
def loaded():
    vocab, ucs, _ = model.load(ROOT)
    return vocab, sorted(ucs.values(), key=lambda u: u["id"])


def test_questions_command_is_deterministic(loaded, capsys):
    vocab, ucs = loaded
    assert cli.main(["--root", str(ROOT), "questions"]) == 0
    first = capsys.readouterr().out
    assert cli.main(["--root", str(ROOT), "questions"]) == 0
    assert capsys.readouterr().out == first
    import csv
    rows = list(csv.DictReader(first.splitlines()))
    assert rows == derive.questions(vocab, sorted(ucs, key=lambda u: (u["node"], int(u["id"].rsplit("UC", 1)[1]))))
    assert {r["Kind"] for r in rows} == {"gap", "verify", "storage", "volume"}
