# Add your Node

1. **Copy a use case file.** `cp data/cern/CERN-UC2.yaml data/<node>/<NODE>-UC1.yaml`. The folder is the Node name in lower case. The file name must equal the `id` inside.
2. **Edit the fields.** Use the [field guide](field-guide.md). Fill only what the use case text or the catalogue states. Leave a field out when you do not know it. Do not guess.
3. **List the technologies.** Use the IDs in `vocab/technologies.yaml`. Mark `D` when the text states it. Mark `V` when you expect it but did not confirm it.
4. **Choose patterns and requirements** from `vocab/patterns.yaml` and `vocab/requirements.yaml`. Put planned or possible future uses in `later`.
5. **Write the Node baseline** in `data/<node>/node.yaml`: the technologies the Node runs, whatever the use case.
6. **Run `ucprofile validate`.** Fix every error. Run `ucprofile derive` and read `questions.csv`: it is your list of open points.
7. **Open a pull request.**

## When the vocabulary does not fit

Do not use a free-text value. Open a pull request that adds the missing entry to `vocab/` with the next free ID, and use it in your file. The WG reviews vocabulary changes, because all Nodes share them.

## Use an AI agent

`skills/extract-usecase/SKILL.md` tells an agent how to fill a profile from a use case text. The agent must quote its evidence. The output goes through `ucprofile validate`, and a person must confirm it before the Node publishes it.
