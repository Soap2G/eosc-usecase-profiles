| Field | Allowed values | Definition |
|---|---|---|
| `id` |  | Node-local identifier, <Node>-UC<n>. Must equal the file name. |
| `gravity_id` (optional) |  | Identifier of the use case in the EOSC Gravity collection, when known. |
| `node` |  | Node that hosts or contributes the use case (short name). Must equal the folder name in lower case. |
| `title` |  | Title as in the Gravity template or the public catalogue. |
| `type` | Scientific, Technical, Training, Training/Technical | Gravity classification. |
| `coordinator` (optional) |  | Person or project that leads the use case. |
| `lead_node` (optional) |  | Node that owns the use case. |
| `offered_by` (optional) | node, user | Who offers the use case. node = the lead Node (or, without one, the Node that contributes it) offers it and the resources for it. user = a user or project offers it. Empty = not stated. |
| `nodes_uc_text` (optional) |  | Nodes named in the Node's own description. |
| `node_use` (optional) |  | Nodes that this use case uses, as stated by its owner, and for what. |
| `catalogue` (optional) |  | What the public EOSC catalogue (eosc.eu) shows. |
| `catalogue.status` (optional) | Planned, In-progress, Completed, To check | Status on eosc.eu. Use To check when not yet looked up. |
| `catalogue.url` (optional) |  | Page on eosc.eu. |
| `catalogue.nodes` (optional) |  | Nodes shown on eosc.eu. |
| `catalogue.note` (optional) |  | A qualifier, for example a mismatch with the use case text. |
| `themes` |  | WG thematic batch. Values come from vocab/themes.yaml. |
| `themes.primary` |  |  |
| `themes.secondary` (optional) |  |  |
| `target_users` (optional) |  | Who uses it. |
| `data` (optional) |  | Each controlled field has a *_note field for the qualifier that the controlled value cannot hold. |
| `data.openness` (optional) | Open, Registered, Restricted, Sensitive | Access conditions of the data. |
| `data.openness_note` (optional) |  |  |
| `data.sources` (optional) |  | Where the data lives (Node, storage system). |
| `data.volume` (optional) | GB, TB, PB, TBD | Order of magnitude of the total, or TBD. |
| `data.volume_note` (optional) |  |  |
| `data.access` (optional) | stream, stage-in, replicate, none | How data reaches compute. Empty list means not stated. |
| `data.access_note` (optional) |  |  |
| `compute` (optional) |  |  |
| `compute.profile` (optional) |  | CPU, I/O, memory, GPU, scale. |
| `compute.orchestration` (optional) |  | What drives execution, and the workflow language. |
| `compute.software_env` (optional) | containers, cvmfs, modules, other | How software is delivered. Empty list means not stated. |
| `compute.software_env_note` (optional) |  |  |
| `compute.mode` (optional) | Interactive, Batch, Both | Usage mode. |
| `patterns` |  | Cross-Node patterns from vocab/patterns.yaml. 'now' is what the use case does or plans to do as described. 'later' is a stated future or potential step. Only 'now' is counted in the derived tables. |
| `patterns.now` |  |  |
| `patterns.later` (optional) |  |  |
| `crosses_boundary` (optional) |  | What crosses the Node boundary: identity, jobs, data, metadata, results. |
| `requirements` |  | Requirements from vocab/requirements.yaml. Same now/later rule as patterns. |
| `requirements.now` |  |  |
| `requirements.later` (optional) |  |  |
| `technologies` |  | Technologies from vocab/technologies.yaml. D = stated in the use case text or the public catalogue. V = expected, to verify with the coordinator. |
| `implementation_status` (optional) |  | What runs today. |
| `gaps` (optional) |  | What is missing or unclear. Each item becomes a question in the 'questions' output. |
| `confidence` | Doc, Mixed, To verify | How much of the row is documented. Doc = all stated. To verify = all expected. |
| `evidence` (optional) |  | Optional. Written by the extraction skill: field name -> quote from the source and where it came from. |
