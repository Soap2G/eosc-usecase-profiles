---
name: extract-usecase
description: Fill an EOSC use case profile (YAML) from the text of a use case description, with a quoted evidence line for every field. Use when asked to profile, extract or enrich a use case for the ucprofile repository.
---

# Extract a use case profile

Input: the text of one use case (a Gravity template, a catalogue page, or similar) and the Node short name.
Output: `data/<node>/<NODE>-UC<n>.yaml` that passes `ucprofile validate`.

## Rules

1. **Evidence or nothing.** Fill a field only when the text states it. For every filled field, add an entry under `evidence:` with the field name, a short exact `quote` from the text, and its `source` (file name or URL). No quote means the field stays out of the file.
2. **Never use your own knowledge to fill a fact.** You may know that a project uses a tool. If the text does not say so, leave the field out. A technology you only expect goes in as `confidence: V`, and `V` is for the case where the text points to it without naming it.
3. **`D` needs a quote.** A technology marked `D` must have a quote in `evidence`.
4. **Use the lists.** Technologies, patterns, requirements and themes must come from `vocab/`. Read the files first. Do not add entries. If nothing fits, write the problem in `gaps`.
5. **`now` or `later`.** A step that the text describes as planned, future or potential goes in `later`.
6. **Controlled field, then note.** Put one allowed value in the controlled field. Put the text's own wording in the `*_note` field.
7. **Write gaps.** List what the text does not say and that the interoperability profile needs: storage system and protocol, data volume, remote submission interface, software delivery. Each gap becomes a question to the coordinator.
8. **Do not invent identifiers.** Leave out `gravity_id` unless the text gives it.
9. **Set `confidence`.** `Doc` if every filled field has a quote. `Mixed` if some technologies are `V`. `To verify` if most are.

## Steps

1. Read `schema/usecase.schema.json`, `docs/field-guide.md` and the four files in `vocab/`.
2. Read the use case text. Extract. Write the YAML.
3. Run `ucprofile validate`. Fix every error.
4. Run `ucprofile derive` and check that `questions.csv` lists your gaps.
5. Report to the user: which fields are filled, which are empty, and the questions. State that a coordinator must confirm the profile before the Node shares it.
