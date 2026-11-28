# Feature name

Date: YYYY-MM-DD
Status: **Draft.** One of: Draft, In progress, Done.

## Problem

Two sentences. Who is blocked, and by what.

## Goal

What is true when this is done. Say what a person can do, not how.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | The first open question | The answer, and the reason in a few words |

## Data

Doctypes, fields and settings this spec reads, writes or adds. Every addition is also listed in `data-model.md` with its reason.

## Phases

Each phase is a thin slice through every layer (doctype, API, UI, test) that you can run and see. Do not build one layer at a time.

### Phase 0: check the site

- What to look up on `evergro.local` and the PBX before any code. Record the answers in **Progress**.

### Phase 1: the tracer bullet

- Build: what you build.
- Check automatically: the test that proves it.
- Check by hand: what you do on `evergro.local` (v15) and what you see.

### Phase 2

## Tests

- Unit: each bug fix has a test. Revert the fix and confirm the test fails.
- Playwright: each user flow.

## Out of scope

What this spec does not do, so nobody adds it by accident.

## Open questions

1. A question, and the default we use until it is answered.

## Progress

- YYYY-MM-DD: Spec written.
