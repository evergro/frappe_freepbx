# Maintain the docs

This file tells you how to write the docs in [`docs/`](docs/). Agents: read it before you add or edit a page. The docs follow the way the Frappe Framework and ERPNext docs are organised and written. Use their structure and habits, not their words: never copy text from them.

## Who reads the docs

A new team member who can code but does not know Frappe or Evergro. Often an intern. They need to understand what the app does, how a browser call reaches FreePBX, run it on their computer and make a first change. Staff who make calls, and the admin who sets up extensions, read the guide pages too.

## What the Frappe docs do, and what we copy

The Frappe and ERPNext docs work because every page has one job and readers always know where they are. Copy these habits:

| Habit | What it means here |
| :--- | :--- |
| Three kinds of page | Every page is a **concept** (what it is and why), a **guide** (how to do one task) or a **reference** (facts to look up). Never mix two on one page |
| Docs follow the product | The table of contents follows what a user does: set up, make a call, take a call, transfer, after the call, the Calls tab, classify an unknown number |
| Short opening | The page starts with one or two sentences that say what the thing is and why it matters. No history, no "In this page we will" |
| Where to find it | A screen page says how to reach it, as a path of the names the UI shows: **Customer** > **Calls**, or the phone icon in the navbar, and its URL |
| Numbered sections | Long guide pages number their main headings: `## 1. Before you start`, `## 2. Make the call`, `## 3. What happens next`, `## 4. Related pages` |
| Before you start | When a task needs something to exist first (an extension on **FreePBX Telephony Agent**, the microphone allowed, HTTPS), the guide lists it first |
| Steps, then a picture | Steps are a numbered list, one action each. A screenshot follows the steps it shows, never before |
| Tables for fields | Settings and doctype fields are a table: field, what it holds, notes |
| Callouts | A side note that saves the reader from a mistake is a quote block that starts with **Note:** or **Warning:**. At most two on a page |
| Code with its place | A code block is preceded by a sentence that says where it goes, and the first line is a comment with the file path |
| API entries | Each method is its own `###` heading with its call signature, a sentence, an arguments table, the response shape and one example |
| Related pages | Every page ends with links to the pages a reader needs next |

What the Frappe docs are not good at, so we do better: they often skip the reason for a rule and the error a reader will see when they get it wrong. Say both.

## Folders

| Folder | Kind | What goes in it |
| :--- | :--- | :--- |
| `docs/index.md` | Concept | Start here: what the app is and a map of the docs |
| `docs/introduction/` | Concept | What the app is, who uses it, how a call flows |
| `docs/guides/` | Guide | One task each, for staff in Desk and CRM and for the admin (for example "Give a user an extension", "Transfer a call") |
| `docs/development/` | Guide | Run it locally, PBX test setup, tests, build, first contribution |
| `docs/reference/` | Reference | API methods, doctypes and fields, routes, settings |
| `docs/images/<folder>/` | | Screenshots for the pages in that folder |

Add a guide page when you add a screen. Add a reference entry when you add a method, doctype or setting. One page per doctype group.

## Write a page

- Write in simple English. Short sentences. One instruction for each step.
- Use the names the UI shows, in bold: **Pay now**, **Schedule**.
- Put the usual case first and the edge cases after it.
- Say what the reader will see when a step works, and the message they get when it fails.
- Keep each paragraph on one line. Do not hard-wrap.
- Link to other pages with relative paths to the `.md` file. Link the first mention of a concept.
- Mark anything that does not exist yet as **Planned** with the spec number, or leave it out. Never describe planned behaviour as if it works.
- Check every statement against the running app. If the app changed, change the page in the same commit.

### Concept page

```markdown
---
title: How a call works
---
One or two sentences on what this is and why it matters.

## The parts

A short paragraph or a table for each part.

## Related pages

- [Run it locally](../development/run-locally.md)
```

### Guide page

```markdown
---
title: Make a call
---
One or two sentences on what the task is and when a staff member does it.

To find it: the phone icon next to any phone number, for example **Customer** > **Details** > **Mobile No** (`/app/customer/<name>`).

## 1. Before you start

- What must exist first.

## 2. Make the call

1. Do the first thing.
2. Do the next thing.

<picture>…</picture>

> **Note:** A side note that prevents a mistake.

## 3. What happens next

What the reader sees, and what the system does.

## 4. Related pages

- [Softphone API](../reference/api.md#get_sip_config)
```

### Reference entry

````markdown
### get_sip_config

`freepbx.api.softphone.get_sip_config()`

Returns the SIP details of the logged-in user's own extension, or `{"configured": false}`. POST. Users with a **FreePBX Telephony Agent** record only.

| Argument | Type | Notes |
| :--- | :--- | :--- |
| none | | The user comes from the session |

Response: `{configured, domain, wss_url, stun, extension, password, display_name}`.

```ts
const config = await frappe.xcall("freepbx.api.softphone.get_sip_config");
```
````

## Screenshots

- Add a screenshot for every screen a user sees. Use the `agent-browser` skill.
- Take each one in light and dark: `docs/images/<folder>/<screen>-light.webp` and `<screen>-dark.webp`.
- Take desktop screens at 1280 px wide. The softphone card is also checked at 390 px, because staff use Desk on phones.
- Use demo data. Never use real customer names, phone numbers or addresses, and never show a SIP password.
- Embed both versions, and write `alt` text that tells what the image shows:

```html
<picture>
  <source srcset="../images/guides/incoming-call-dark.webp" media="(prefers-color-scheme: dark)">
  <img src="../images/guides/incoming-call-light.webp" alt="The incoming call card showing Sales: Thabo Nkosi with Decline and Answer buttons">
</picture>
```

- Open each image before you commit. Check that the text is sharp, nothing is loading or cut off, and the image shows what the text says.

## Before you commit

- The page is one kind: concept, guide or reference.
- The page matches the running app, planned things are marked, and the links work.
- No screenshot shows a real phone number or a SIP password.
- Each new screenshot has a light and a dark version.
- The commit message uses `docs(<folder>): summary`.
