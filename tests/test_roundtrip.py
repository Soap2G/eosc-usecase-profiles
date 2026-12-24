"""Task 2 of the plan: importer and exporter. Acceptance: round trip without loss,
same output on two runs. The CERN example workbook lives at examples/ucprofile-cern-example.xlsx."""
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


def _normalise(doc):
    """The sheet keeps D and V technologies in two columns, so import writes D first, then V.
    The (id, confidence) pairs are what carries information; their list order does not."""
    doc = yaml.safe_load(yaml.safe_dump(doc))
    doc["technologies"] = sorted(doc["technologies"], key=lambda t: t["id"])
    return doc


def test_export_is_byte_identical_on_two_runs(exported, tmp_path):
    out = tmp_path / "again.xlsx"
    assert cli.main(["--root", str(ROOT), "export", "--out", str(out)]) == 0
    assert exported.read_bytes() == out.read_bytes()


def test_round_trip_export_import(exported, tmp_path):
    out = tmp_path / "data"
    assert cli.main(["--root", str(ROOT), "import", "--workbook", str(exported), "--out", str(out)]) == 0
    gold = _gold()
    assert len(gold) == 8
    for path, doc in gold.items():
        back = _load_yaml(out / "cern" / path.name)
        assert _normalise(back) == _normalise(doc), path.name


def test_committed_example_workbook_round_trips(tmp_path):
    pytest.importorskip("openpyxl")
    assert WORKBOOK.exists(), "examples/ucprofile-cern-example.xlsx is missing: run 'ucprofile export --out examples/ucprofile-cern-example.xlsx'"
    out = tmp_path / "data"
    assert cli.main(["--root", str(ROOT), "import", "--workbook", str(WORKBOOK), "--out", str(out)]) == 0
    for path, doc in _gold().items():
        assert _normalise(_load_yaml(out / "cern" / path.name)) == _normalise(doc), path.name


def test_imported_data_passes_validation(tmp_path):
    pytest.importorskip("openpyxl")
    copy = tmp_path / "repo"
    for d in ("schema", "vocab", "data"):
        shutil.copytree(ROOT / d, copy / d)
    assert cli.main(["--root", str(copy), "import", "--workbook", str(WORKBOOK), "--out", str(copy / "data")]) == 0
    assert model.validate(copy) == []


def test_import_rejects_unknown_technology(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    from ucprofile import template
    wb = openpyxl.load_workbook(WORKBOOK)
    ws = wb["UC_Profiles"]
    ws[f"{template.COL['Technologies (D)']}3"] = "T01, T99"  # first data row
    broken = tmp_path / "broken.xlsx"
    wb.save(broken)
    out = tmp_path / "data"
    assert cli.main(["--root", str(ROOT), "import", "--workbook", str(broken), "--out", str(out)]) == 1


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
