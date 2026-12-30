"""The use case to Node graph: connections are derived from the data, and the page is self-contained."""
import json
import re
from pathlib import Path

from ucprofile import graph, model

ROOT = Path(__file__).resolve().parent.parent

# Test-only data. These Nodes and use cases do not exist.
VOCAB = {"technologies": [
    {"id": "T01", "name": "AAI", "layer": "Identity and access"},
    {"id": "T03", "name": "Runner", "layer": "Workflow orchestration"},
    {"id": "T04", "name": "Language", "layer": "Workflow language"},
    {"id": "T12", "name": "Store", "layer": "Storage"},
    {"id": "T15", "name": "Manager", "layer": "Data management"},
]}
UCS = [{"id": "X-UC1", "node": "ALPHA", "title": "Test </script><b>title</b> & more", "technologies": [
    {"id": "T01", "confidence": "D"}, {"id": "T03", "confidence": "V"},
    {"id": "T04", "confidence": "D"}, {"id": "T12", "confidence": "V"},
    {"id": "T15", "confidence": "D"}]}]
NODES = [
    {"node": "ALPHA", "technologies": [
        {"tech": "T01", "confidence": "D"}, {"tech": "T03", "confidence": "D"},
        {"tech": "T04", "confidence": "D"}, {"tech": "T12", "confidence": "D"}]},
    {"node": "BETA", "technologies": [{"tech": "T01", "confidence": "D"}, {"tech": "T15", "confidence": "V"}]},
]


def _edges(data):
    return {(e["uc"], e["node"], e["cat"]): e for e in data["edges"]}


def test_two_nodes_one_edge_per_category():
    data = graph.derive_graph(VOCAB, UCS, NODES)
    assert [n["id"] for n in data["nodes"]] == ["ALPHA", "BETA"]
    edges = _edges(data)
    assert len(edges) == len(data["edges"])
    assert set(edges) == {("X-UC1", "ALPHA", "workload"), ("X-UC1", "ALPHA", "storage"),
                          ("X-UC1", "BETA", "management")}  # T01 (AAI) makes no connection
    assert [t["id"] for t in edges["X-UC1", "ALPHA", "workload"]["techs"]] == ["T03", "T04"]


def test_confidence_needs_d_on_both_sides():
    edges = _edges(graph.derive_graph(VOCAB, UCS, NODES))
    assert edges["X-UC1", "BETA", "management"]["confidence"] == "V"  # D and V
    assert edges["X-UC1", "ALPHA", "storage"]["confidence"] == "V"    # V and D
    assert edges["X-UC1", "ALPHA", "workload"]["confidence"] == "D"   # one of two is D and D


def test_uncovered_means_in_no_baseline():
    assert graph.derive_graph(VOCAB, UCS, NODES)["ucs"][0]["uncovered"] == []
    assert [t["id"] for t in graph.derive_graph(VOCAB, UCS, NODES[:1])["ucs"][0]["uncovered"]] == ["T15"]
    assert [t["id"] for t in graph.derive_graph(VOCAB, UCS, [])["ucs"][0]["uncovered"]] == [
        "T03", "T04", "T12", "T15"]


def test_every_vocabulary_layer_is_mapped():
    vocab, _, _ = model.load(ROOT)
    known = {c for c, _ in graph.CATEGORIES}
    assert {t["layer"] for t in vocab["technologies"]} <= set(graph.LAYER_CATEGORY)
    assert set(graph.LAYER_CATEGORY.values()) <= known | graph.NOT_SHOWN


def test_data_is_escaped_and_the_page_is_self_contained():
    body = graph.graph_body(VOCAB, UCS, NODES)
    assert "<b>title</b>" not in body
    assert body.count("</script>") == 2
    embedded = re.search(r'class="ucg-data">(.*?)</script>', body, re.S).group(1)
    assert "<" not in embedded
    assert json.loads(embedded)["ucs"][0]["title"] == UCS[0]["title"]
    assert "innerHTML" not in body
    assert not re.search(r'(src|href)="(https?:)?//', body) and "@import" not in body


def test_repository_data():
    vocab, ucs, nodes = model.load(ROOT)
    ucs, baselines = list(ucs.values()), list(nodes.values())
    data = graph.derive_graph(vocab, ucs, baselines)
    layer = {t["id"]: t["layer"] for t in vocab["technologies"]}
    listed = {u["id"]: {t["id"] for t in u["technologies"]
                        if graph.LAYER_CATEGORY[layer[t["id"]]] not in graph.NOT_SHOWN} for u in ucs}
    for u in data["ucs"]:
        matched = {t["id"] for e in data["edges"] if e["uc"] == u["id"] for t in e["techs"]}
        assert matched | {t["id"] for t in u["uncovered"]} == listed[u["id"]]
    body = graph.graph_body(vocab, ucs, baselines)
    lower = body.lower()
    assert "readiness" not in lower and "score" not in lower and " a-to-e" not in lower
    for u in ucs:
        assert f'href="usecase/{u["id"]}.html"' in body


def test_stated_node_use_connects_without_technologies():
    vocab = {"technologies": []}
    uc = {"id": "A-UC1", "node": "A", "title": "t", "technologies": [],
          "node_use": [{"node": "B", "for": ["storage", "compute"]}]}
    edges = graph.derive_graph(vocab, [uc], [{"node": "B", "technologies": []}])["edges"]
    assert [(e["cat"], e["confidence"], e["used"]) for e in edges] == [("workload", "D", True), ("storage", "D", True)]


def _status(uc_extra, baselines):
    uc = {**UCS[0], **uc_extra}
    return {x["node"]: x for x in graph.derive_status(graph.derive_graph(VOCAB, [uc], baselines))}


def test_any_one_criterion_is_enough_to_light_or_mark_a_path():
    store = {"tech": "T12", "confidence": "D"}
    run = {"tech": "T03", "confidence": "D"}
    nodes = [{"node": "BOTH", "technologies": [store, run]}, {"node": "ONLY", "technologies": [store]},
             {"node": "SAID", "technologies": []}, {"node": "NONE", "technologies": []}]
    got = _status({"node_use": [{"node": "SAID", "for": ["storage"]}]}, nodes)
    assert (got["BOTH"]["state"], got["BOTH"]["verified"], got["BOTH"]["declared"]) == ("on", True, False)
    assert (got["ONLY"]["state"], got["ONLY"]["verified"]) == ("maybe", False)
    assert [m["at"] for m in got["ONLY"]["missing"] if m["name"] == "Runner"] == [["BOTH"]]
    assert (got["SAID"]["state"], got["SAID"]["uses"]) == ("on", ["storage"])
    assert (got["NONE"]["state"], got["NONE"]["nodata"]) == ("off", True)


def test_unverified_technologies_do_not_verify_a_node():
    nodes = [{"node": "GUESS", "technologies": [{"tech": "T12", "confidence": "V"}, {"tech": "T03", "confidence": "D"}]}]
    assert _status({}, nodes)["GUESS"]["state"] == "maybe"


def test_the_proposing_node_is_active_on_its_own_use_case():
    vocab, ucs, nodes = model.load(ROOT)
    data = graph.derive_status(graph.derive_graph(vocab, list(ucs.values()), list(nodes.values())))
    home = [x for x in data if x["home"]]
    assert len(home) == len(ucs) and all(x["state"] == "on" and x["declared"] for x in home)


def test_only_a_node_offered_use_case_gives_its_node_the_resources():
    def alpha(**extra):
        data = graph.derive_status(graph.derive_graph(VOCAB, [{**UCS[0], **extra}], NODES))
        return {x["node"]: x for x in data}
    assert alpha(offered_by="node")["ALPHA"]["home"]
    assert alpha(offered_by="node", lead_node="BETA")["BETA"]["home"]
    for extra in ({"offered_by": "user"}, {}):
        assert not any(x["home"] for x in alpha(**extra).values())
