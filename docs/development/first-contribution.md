---
title: First contribution
---
How a change goes from a spec to a commit in this app. Read [`AGENTS.md`](../../AGENTS.md) first: it has the rules.

## 1. Before you start

- The app runs on your bench ([Run it locally](run-locally.md)).
- You have read the spec for your change in [`specs/`](../../specs/README.md) and its **Phase 0** results.

## 2. Make the change

1. Make a branch: `feat/<topic>`, `fix/<topic>` or `docs/<topic>`.
2. Do one phase of the spec, nothing more.
3. Add or update tests. For a bug fix, check the test fails without the fix.
4. Run `ruff check .`, `ruff format .` and `bench --site evergro.local run-tests --app freepbx`.
5. Make the call by hand as the phase says, on `evergro.local`.
6. If you added or removed files, run `python3 scripts/generate_tree.py --write`.
7. Update the docs page the change affects, and tick the phase in the spec's **Progress**.
8. Commit with `type(scope): summary`, for example `feat(softphone): ring the browser on incoming calls`.

> **Warning:** Never put an extension password, a CDR password or a real customer number in a test, a screenshot or a commit.

## 3. Related pages

- [`DOCS.md`](../../DOCS.md): how to write the docs
- [Doctypes and fields](../reference/doctypes.md)
