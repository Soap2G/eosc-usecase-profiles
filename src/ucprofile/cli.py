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
    sub.add_parser("field-guide", help="print the field guide as Markdown, from the schema")
    args = p.parse_args(argv)
    root = Path(args.root)

    if args.cmd == "field-guide":
        print(_field_guide(root))
        return 0
    errors = model.validate(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"{len(errors)} error(s)", file=sys.stderr)
        return 1
    if args.cmd == "validate":
        _, ucs, _ = model.load(root)
        print(f"OK: {len(ucs)} use case(s)")
        return 0
    vocab, ucs, nodes = model.load(root)
    if args.cmd == "export-template":
        from . import template
        order = sorted(ucs.values(), key=lambda u: (u["node"], int(u["id"].rsplit("UC", 1)[1])))
        template.build(vocab, [] if args.empty else order, nodes, args.out)
        print(f"Wrote {args.out}")
        return 0
    tables = derive.write_all(vocab, list(ucs.values()), args.out)
    print(f"Wrote {', '.join(f'{n}.csv' for n in tables)} to {args.out}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
