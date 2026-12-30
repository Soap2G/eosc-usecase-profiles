"""The static site mock-up: built from data/ only, Mock-up on every page, nothing graded."""
from pathlib import Path

import pytest

from ucprofile import cli, model

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    out = tmp_path_factory.mktemp("site")
    assert cli.main(["--root", str(ROOT), "site", "--out", str(out)]) == 0
    return out


def test_site_builds_the_views(built):
    assert (built / "index.html").exists()
    assert (built / "matrix.html").exists()
    assert (built / "graph.html").exists()
    _, ucs, _ = model.load(ROOT)
    for uc_id in (u["id"] for u in ucs.values()):
        assert (built / "usecase" / f"{uc_id}.html").exists()


def test_mock_up_is_on_every_page(built):
    for page in built.rglob("*.html"):
        assert "Mock-up" in page.read_text(encoding="utf-8"), page


def test_pages_do_not_grade(built):
    """The site reports the data; it must not grade a use case or a Node."""
    for page in built.rglob("*.html"):
        text = page.read_text(encoding="utf-8").lower()
        assert "readiness" not in text and "score" not in text and " a-to-e" not in text, page


def test_use_case_page_shows_the_profile(built):
    text = (built / "usecase" / "CERN-UC2.html").read_text(encoding="utf-8")
    for expected in ("Federated Open Data Analysis", "REANA", "R02", "T03", "Which remote interface REANA dispatches to"):
        assert expected in text, expected
