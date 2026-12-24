import argparse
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


def _check_imported(root, out, docs):
    """Check the imported rows: schema always, vocabulary when the repo has one,
    and the full repo check when the rows landed in <root>/data."""
    if (root / "vocab").is_dir() and out.resolve() == (root / "data").resolve():
        return model.validate(root)
    errors = []
    schema = root / "schema/usecase.schema.json"
    if schema.exists():
        errors += [e for doc in docs for e in model._schema_errors(schema, doc, doc["id"])]
    if (root / "vocab").is_dir():
        vocab, _, _ = model.load(root)
        ids = model._vocab_ids(vocab, [])
        for doc in docs:
            label = doc["id"]
            for t in doc["technologies"]:
                if t["id"] not in ids["technologies"]:
                    errors.append(f"{label}: unknown technology '{t['id']}'")
            for field, kind in (("patterns", "patterns"), ("requirements", "requirements")):
                for v in (*doc[field]["now"], *doc[field].get("later", [])):
                    if v not in ids[kind]:
                        errors.append(f"{label}: unknown {kind[:-1]} '{v}'")
            for v in doc["themes"].values():
                if v not in ids["themes"]:
                    errors.append(f"{label}: unknown theme '{v}'")
    return errors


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
    i.add_argument("--out", default="data", help="target data directory (default: data)")
    q = sub.add_parser("questions", help="print the coordinator questions as CSV")
    q.add_argument("--out", default=None, help="write to this file instead of stdout")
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
        docs = importer.parse(args.workbook)
        if not docs:
            print("import: no use case rows found in UC_Profiles", file=sys.stderr)
            return 1
        written = importer.write_all(docs, Path(args.out))
        print(f"Wrote {len(written)} file(s) to {args.out}/")
        errors = _check_imported(root, Path(args.out), docs)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            print(f"{len(errors)} error(s): run 'ucprofile validate' for the full check", file=sys.stderr)
            return 1
        return 0
    vocab, ucs, nodes = model.load(root)
    if args.cmd in ("export-template", "export"):
        from . import template
        order = sorted(ucs.values(), key=lambda u: (u["node"], int(u["id"].rsplit("UC", 1)[1])))
        template.build(vocab, [] if getattr(args, "empty", False) else order, nodes, args.out)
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
    tables = derive.write_all(vocab, list(ucs.values()), args.out)
    print(f"Wrote {', '.join(f'{n}.csv' for n in tables)} to {args.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
