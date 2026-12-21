# EOSC use case profiles

Shared schema, vocabularies and tools to describe the use cases that EOSC Nodes host, at the **technology level**: identity, workload submission, containers, storage, data access, data management. The goal is to see which capabilities recur across use cases, so the *Federated Storage and Compute* working group can derive a minimal interoperability profile.

> **Status: draft v0.** Started from the CERN Node worked example (8 use cases, 23 technologies, 7 patterns, 18 requirements). Not endorsed by the WG or by EOSC Gravity. The `data/cern/` rows come from the Node's own use case texts and the public catalogue, and part of them still need confirmation by the coordinators (marked `V`).

## The idea in one paragraph

A Node writes **one YAML file per use case**. Each file names its technologies, patterns and requirements by ID, from shared lists in `vocab/`. The tool **checks** the files and **derives** every count, matrix, priority and question list. No number is typed by hand, so the tables stay correct when a Node adds or changes a row.

```
schema/    JSON Schema: use case profile, Node baseline
vocab/     shared lists: technologies, patterns, requirements, themes
data/      <node>/<id>.yaml per use case, <node>/node.yaml per Node baseline
src/       the ucprofile command
skills/    extract-usecase: an agent skill that fills a profile from a use case text
docs/      add-a-node, field-guide (generated), glossary
tests/     the CERN rows as a gold set, and failure cases
```

## Use it

```bash
pip install -e ".[test]"
ucprofile validate            # schema, vocabularies, cross-references
ucprofile derive --out derived/   # CSV tables, to paste into a sheet if you wish
pytest -q
ucprofile export-template --out template.xlsx   # needs: pip install ".[xlsx]"
```

`export-template` writes the Node-facing workbook: README, `UC_Profiles` (the only tab a Node fills, with dropdowns), `Vocab` and `Summary` (formulas only). It opens in Excel, Numbers and Google Sheets.

`derive` writes `tech_matrix.csv`, `patterns.csv`, `requirements.csv`, `themes.csv` and `questions.csv`. The questions are the list to send to coordinators. A gap or a `V` item gives one question, and it disappears when the data are filled in.

## Add your Node

See [docs/add-a-node.md](docs/add-a-node.md). In short: copy one file in `data/cern/`, fill it in, run `ucprofile validate`, open a pull request. Field definitions: [docs/field-guide.md](docs/field-guide.md). Terms: [docs/glossary.md](docs/glossary.md).

## Rules that the data follow

- **`now` and `later` are separate.** A pattern or requirement that a use case plans or may use later goes in `later`. Only `now` is counted. (In the first spreadsheet, "later" uses were counted. This moved R02 from High to Medium.)
- **D or V on every technology.** `D` = stated in the use case text or catalogue. `V` = expected, to verify with the coordinator.
- **Controlled values plus a note.** A controlled field (for example `data.openness`) holds one allowed value. The qualifier goes in the `*_note` field.
- **Node-wide technology goes in `node.yaml`**, not in each use case.
- **Priority is a share, not a vote.** High: at least 75 % of the use cases in `data/`. Medium: at least 37.5 %. This reflects who contributed rows. With one Node, it shows that Node's way of working. Read `# Nodes` next to it.

## Licence

MIT. See `LICENSE`.
