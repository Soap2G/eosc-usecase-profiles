"""Load the repository data and check it. Nothing here touches the network."""
import json
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

VOCAB_FILES = {  # name -> required keys (every entry also needs a unique 'id')
    "technologies": ("name", "layer"),
    "patterns": ("name", "description"),
    "requirements": ("requirement", "layer"),
}


def _yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load(root):
    """Return (vocab, usecases, nodes). usecases and nodes map file path -> parsed YAML."""
    root = Path(root)
    vocab = {name: _yaml(root / "vocab" / f"{name}.yaml") for name in (*VOCAB_FILES, "themes")}
    usecases, nodes = {}, {}
    for path in sorted((root / "data").glob("*/*.yaml")):
        (nodes if path.name == "node.yaml" else usecases)[path] = _yaml(path)
    return vocab, usecases, nodes


def _schema_errors(schema_path, doc, label):
    validator = Draft202012Validator(json.loads(schema_path.read_text(encoding="utf-8")))
    for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in err.absolute_path) or "(top)"
        yield f"{label}: {where}: {err.message}"


def _vocab_ids(vocab, errors):
    ids = {}
    for name, required in VOCAB_FILES.items():
        seen = set()
        for entry in vocab[name]:
            for key in ("id", *required):
                if not entry.get(key):
                    errors.append(f"vocab/{name}.yaml: {entry.get('id', '?')}: missing '{key}'")
            if entry.get("id") in seen:
                errors.append(f"vocab/{name}.yaml: duplicate id {entry['id']}")
            seen.add(entry.get("id"))
        ids[name] = seen
    if len(set(vocab["themes"])) != len(vocab["themes"]):
        errors.append("vocab/themes.yaml: duplicate theme")
    ids["themes"] = set(vocab["themes"])
    return ids


def validate(root):
    """Return a list of error strings. An empty list means the data are valid."""
    root = Path(root)
    errors = []
    vocab, usecases, nodes = load(root)
    ids = _vocab_ids(vocab, errors)

    def refs(label, values, kind):
        for v in values:
            if v not in ids[kind]:
                errors.append(f"{label}: unknown {kind[:-1] if kind != 'themes' else 'theme'} '{v}'")

    seen_ids = {}
    for path, doc in usecases.items():
        label = str(path.relative_to(root))
        errs = list(_schema_errors(root / "schema/usecase.schema.json", doc, label))
        errors += errs
        if errs:
            continue
        if doc["id"] != path.stem:
            errors.append(f"{label}: id '{doc['id']}' differs from the file name")
        if doc["node"].lower() != path.parent.name:
            errors.append(f"{label}: node '{doc['node']}' differs from the folder name")
        if doc["id"] in seen_ids:
            errors.append(f"{label}: id also used in {seen_ids[doc['id']]}")
        seen_ids[doc["id"]] = label
        refs(label, [t["id"] for t in doc["technologies"]], "technologies")
        refs(label, [*doc["themes"].values()], "themes")
        for field, kind in (("patterns", "patterns"), ("requirements", "requirements")):
            now, later = doc[field]["now"], doc[field].get("later", [])
            refs(label, [*now, *later], kind)
            if set(now) & set(later):
                errors.append(f"{label}: {field} in both 'now' and 'later': {sorted(set(now) & set(later))}")
        tech_ids = [t["id"] for t in doc["technologies"]]
        if len(tech_ids) != len(set(tech_ids)):
            errors.append(f"{label}: a technology is listed twice")
        known = {n.get("node") for n in nodes.values()}
        offering = doc.get("offered_by") == "node" and doc.get("lead_node")
        if offering and offering not in known:
            errors.append(f"{label}: offered_by: no data/<node>/node.yaml for lead_node '{offering}'")
        used = [n["node"] for n in doc.get("node_use", [])]
        errors += [f"{label}: node_use: no data/<node>/node.yaml for '{n}'" for n in used if n not in known]
        if len(used) != len(set(used)):
            errors.append(f"{label}: node_use: a Node is listed twice")

    for path, doc in nodes.items():
        label = str(path.relative_to(root))
        errs = list(_schema_errors(root / "schema/node.schema.json", doc, label))
        errors += errs
        if not errs:
            if doc["node"].lower() != path.parent.name:
                errors.append(f"{label}: node '{doc['node']}' differs from the folder name")
            refs(label, [t["tech"] for t in doc["technologies"]], "technologies")
    if not usecases:
        errors.append("data/: no use case files found")
    return errors
