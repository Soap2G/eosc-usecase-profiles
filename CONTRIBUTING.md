# Contributing

This repository is a starting point. All contributions that make it easier for another Node to use are welcome, from a one-word fix to a new column.

## Tell us what did not fit

Open an **issue**. Good first issues:
- "My Node has a technology that is not in the vocabulary" (name it, give the layer and the interface).
- "This column does not apply to us" or "I could not fill this field".
- "This entry names a product. The interface is …".

## Change the data or the vocabulary

1. Fork the repository and make a branch.
2. Edit the files in `vocab/` or `data/<your-node>/`. For a new vocabulary entry, use the next free ID and fill every key that its neighbours have.
3. Run `ucprofile validate` and `pytest -q`. Fix every error.
4. Open a pull request and say which Node you speak for.

Vocabulary changes affect all Nodes, so they are discussed in the pull request before they are merged. Nothing is binding for a Node: you can always keep your own fork.

## Rules for entries

- Write only what the use case text or the public catalogue states. Mark anything else `V`.
- Keep controlled values controlled. Put qualifiers in the note field.
- Use simple, short sentences. Many readers are not native English speakers.
