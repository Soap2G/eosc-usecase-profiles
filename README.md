# EOSC use case profiles

**A starting point, not a standard.** This repository helps EOSC Nodes describe their use cases at the *technology level* (identity, workload submission, containers, storage, data access, data management). The aim is to see which capabilities recur across Nodes, as input for the *Federated Storage and Compute* working group. Nothing here is endorsed by the WG or by EOSC Gravity. Take it, change it to fit your Node, and tell us what you changed.

## Make your own spreadsheet (no install)

1. Download **[ucprofile-blank.xlsx](https://github.com/Soap2G/eosc-usecase-profiles/releases/tag/v0.1.0-draft)**. It has the tabs, dropdowns, shared vocabulary and formulas, and no rows.
2. In Google Sheets: *File → Import → Upload*. Choose "Replace spreadsheet" or "Insert new sheet".
3. Fill the `UC_Profiles` tab, one row per use case. The `README` tab inside the file gives the four steps.

To see a filled example, download **ucprofile-cern-example.xlsx** from the same page. It holds the 8 use cases of the CERN Node.

Change what does not fit: edit the notes and the vocabulary, and **hide** columns you do not need. Do not delete or move columns: the `Summary` tab reads fixed column positions. Add your own columns at the right end.

## Make your own, with git

```bash
git clone https://github.com/Soap2G/eosc-usecase-profiles && cd eosc-usecase-profiles
pip install -e ".[test,xlsx]"
ucprofile export-template --empty --out my-node.xlsx    # blank workbook
ucprofile validate                                      # check the YAML in data/
ucprofile derive --out derived/                         # counts, matrix, open questions as CSV
ucprofile export --out my-node.xlsx                      # filled workbook from data/ (tabs UC_Profiles and Node_Technologies)
ucprofile import --workbook my-node.xlsx                # workbook back to data/<node>/*.yaml, checked first; writes nothing on error
ucprofile questions                                     # the questions for the coordinators, as CSV
ucprofile site --out site                                # static site mock-up: use case index, use case pages, technology matrix, use case to Node graph
```

A Node can also keep its use cases as **YAML files** (`data/<node>/<id>.yaml`) and review them by pull request. The checker enforces the schema and the shared vocabulary. See [docs/add-a-node.md](docs/add-a-node.md), the [field guide](docs/field-guide.md) and the [glossary](docs/glossary.md).

## What is fixed and what is open

This is a first cut, made from one Node's worked example (8 CERN use cases). Expect it to change.

**Small, and worth keeping:**
- Every technology is marked **D** (the text or the catalogue states it) or **V** (expected, to verify). Verify items become questions for the coordinator.
- **`now` and `later` are separate.** Only `now` is counted.
- A controlled field holds one allowed value. The qualifier goes in a note.
- Counts are **computed**, never typed. They describe the sample, not a ranking. Read `# Nodes` next to each count.

**Open. We want help with these:**
- **Vocabulary.** It comes from a HEP Node. It lacks, for example, Galaxy and Pulsar, GA4GH TES/WES/DRS, iRODS, Onedata, dCache, Globus, plain VMs, ARC-CE, DIRAC, and anything for federated ML training and HPC. Please add what your Node uses.
- **Technology, not tool.** Many entries name a product. A profile needs the interface (protocol, API, token profile). Please help move entries to that level.
- **Supply side.** The sheet records what use cases need. A profile also needs what each Node offers at its boundary, and which software provides it. This is not built yet.
- **Gravity.** Rows should carry the Gravity ID, and the schema should serve as enrichment columns for Gravity's collection, not a second catalogue. We need EOSC Gravity's view on this.
- **Fewer fields.** 37 columns is too many for a Node to fill. Tell us which ones you would drop.

How to contribute: [CONTRIBUTING.md](CONTRIBUTING.md).

## Layout

```
schema/    JSON Schema: use case profile, Node baseline
vocab/     shared lists: technologies, patterns, requirements, themes
data/      <node>/<id>.yaml per use case, <node>/node.yaml per Node baseline
src/       the ucprofile command
skills/    extract-usecase: an agent skill that drafts a profile from a use case text
docs/      add-a-node, field-guide (generated), glossary
tests/     the CERN rows as a gold set, and failure cases
```

## Licence

MIT. See `LICENSE`.
