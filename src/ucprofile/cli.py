import argparse
import shutil
import sys
from pathlib import Path

from . import derive, model


def _field_guide(root):
    import json
    schema = json.loads((root / "schema/usecase.schema.json").read_text(encoding="utf-8"))
    lines = ["| Field | Allowed values | Definition |", "|---|---|---|"]

    def walk(props, prefix, required):
        for name, spec in props.items():
            spec = spec.get("$ref") and {**schema["$defs"][spec["$ref"].split("/")[-1]], **spec} or spec
            path = prefix + name
            items = spec.get("items", {})
            allowed = ", ".join(spec.get("enum") or items.get("enum") or []) or ""
            mark = "" if name in required else " (optional)"
            lines.append(f"| `{path}`{mark} | {allowed} | {spec.get('description', '')} |")
            if spec.get("type") == "object" and "properties" in spec:
                walk(spec["properties"], path + ".", spec.get("required", []))
    walk(schema["properties"], "", schema["required"])
    return "\n".join(lines)


def _check_imported(root, ucs, nodes):
    """Run the full repository check (model.validate) on the imported documents, in a scratch copy
    of schema/ and vocab/, so that nothing is written to the target before the check passes."""
    import tempfile
    from . import importer
    with tempfile.TemporaryDirectory() as tmp:
        for d in ("schema", "vocab"):
            if not (root / d).is_dir():
                return [f"import: {root / d} not found: use --root to point at a ucprofile repository"]
            shutil.copytree(root / d, Path(tmp) / d)
        # A Node with no technologies has no row in the workbook, and import never deletes a node.yaml:
        # check against the baselines the repository already has, with the imported ones on top.
        for path in (root / "data").glob("*/node.yaml"):
            (Path(tmp) / "data" / path.parent.name).mkdir(parents=True)
            shutil.copy(path, Path(tmp) / "data" / path.parent.name / "node.yaml")
        importer.write_all(ucs, nodes, Path(tmp) / "data")
        return model.validate(tmp)


def main(argv=None):
    p = argparse.ArgumentParser(prog="ucprofile", description=__doc__)
    p.add_argument("--root", default=".", help="repository root (default: current directory)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate", help="check data against the schemas and vocabularies")
    d = sub.add_parser("derive", help="write the derived tables as CSV")
    d.add_argument("--out", default="derived", help="output directory (default: derived)")
    t = sub.add_parser("export-template", help="write the Node-facing workbook (.xlsx); needs: pip install '.[xlsx]'")
    t.add_argument("--out", default="ucprofile-template.xlsx")
    t.add_argument("--empty", action="store_true", help="no use case rows: a blank template for your own Node")
    e = sub.add_parser("export", help="write the filled workbook (.xlsx) from data/ (same as export-template); needs: pip install '.[xlsx]'")
    e.add_argument("--out", default="ucprofile.xlsx")
    i = sub.add_parser("import", help="read a workbook (.xlsx) back into YAML files at <out>/<node>/<id>.yaml; needs: pip install '.[xlsx]'")
    i.add_argument("--workbook", required=True, help="the .xlsx file to read")
    i.add_argument("--out", default=None, help="target data directory (default: <root>/data)")
    q = sub.add_parser("questions", help="print the coordinator questions as CSV")
    q.add_argument("--out", default=None, help="write to this file instead of stdout")
    s = sub.add_parser("site", help="build the static site mock-up (index, use case pages, technology matrix)")
    s.add_argument("--out", default="site", help="output directory (default: site)")
    sub.add_parser("field-guide", help="print the field guide as Markdown, from the schema")
    args = p.parse_args(argv)
    root = Path(args.root)

    if args.cmd == "field-guide":
        print(_field_guide(root))
        return 0
    if args.cmd != "import":  # import checks what it wrote itself, so it can start from an empty tree
        errors = model.validate(root)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            print(f"{len(errors)} error(s)", file=sys.stderr)
            return 1
    if args.cmd == "validate":
        _, ucs, _ = model.load(root)
        print(f"OK: {len(ucs)} use case(s)")
        return 0
    if args.cmd == "import":
        from . import importer
        docs, node_docs, errors = importer.read(args.workbook)
        if not docs:
            errors.append("import: no use case rows found in UC_Profiles")
        errors += _check_imported(root, docs, node_docs) if not errors else []
        if errors:
            print("\n".join(errors), file=sys.stderr)
            print(f"{len(errors)} error(s): nothing was written", file=sys.stderr)
            return 1
        if node_docs is None:
            print("import: no Node_Technologies rows: node.yaml not written, existing node.yaml not changed", file=sys.stderr)
        out = Path(args.out) if args.out else root / "data"
        written = importer.write_all(docs, node_docs, out)
        print(f"Wrote {len(written)} file(s) to {out}/")
        return 0
    vocab, ucs, nodes = model.load(root)
    if args.cmd in ("export-template", "export"):
        from . import template
        order = sorted(ucs.values(), key=lambda u: (u["node"], int(u["id"].rsplit("UC", 1)[1])))
        empty = getattr(args, "empty", False)
        template.build(vocab, [] if empty else order, {} if empty else nodes, args.out)
        print(f"Wrote {args.out}")
        return 0
    if args.cmd == "questions":
        import csv
        order = sorted(ucs.values(), key=lambda u: (u["node"], int(u["id"].rsplit("UC", 1)[1])))
        rows = derive.questions(vocab, order)
        if args.out:
            with open(args.out, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=["UC", "Ask", "Kind", "Question"])
                w.writeheader()
                w.writerows(rows)
            print(f"Wrote {args.out}")
        else:
            w = csv.DictWriter(sys.stdout, fieldnames=["UC", "Ask", "Kind", "Question"])
            w.writeheader()
            w.writerows(rows)
        return 0
    if args.cmd == "site":
        from . import site
        order = sorted(ucs.values(), key=lambda u: (u["node"], int(u["id"].rsplit("UC", 1)[1])))
        written = site.build(vocab, order, list(nodes.values()), args.out)
        print(f"Wrote {len(written)} page(s) to {args.out}/")
        return 0
    tables = derive.write_all(vocab, list(ucs.values()), args.out)
    print(f"Wrote {', '.join(f'{n}.csv' for n in tables)} to {args.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
