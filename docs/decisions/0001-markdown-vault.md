# 0001 — Store notes as a Markdown vault

- **Status:** Accepted
- **Date:** 2026-10-26

## Context

Today, `pad.py` saves notes as `.html` (the editor's rich-text export) or `.txt`, wherever the
user picks in a save dialog. There is no shared folder, and no way to link notes together.

The planned features need more than that:

- **Links and a graph** need note-to-note links that are easy to find by reading the files.
- **An AI second brain** needs text an AI can read cleanly, without markup noise.
- **Principle 1** ([vision](../01-vision.md)): notes must be plain files the user owns.

## Options considered

| Option | Good | Bad |
|--------|------|-----|
| **Markdown vault**: `.md` files in one folder, `[[wikilinks]]` | Human-readable; opens in any editor (and in Obsidian); links are easy to parse; ideal for AI and git | Some rich formatting (e.g. text colour) has no standard Markdown form |
| Keep `.html` files | No migration; keeps every formatting detail | Noisy markup; links and headings are hard to parse reliably; poor for AI and diffs |
| SQLite database | Fast queries | Notes are no longer files you can open elsewhere; harder to back up and inspect |

## Decision

Notes are **Markdown files inside a vault folder**. Links use the Obsidian `[[wikilink]]` form, so
a sojunote vault can also be opened in Obsidian.

A database may still exist, but only as a **cache** (for search and the link index) that can be
deleted and rebuilt from the files at any time. The files are the single source of truth.

## Consequences

- Opening/saving must convert between the editor and Markdown. The exact approach (and what
  formatting survives) is covered in the architecture doc and editor feature spec.
- Formatting with no Markdown equivalent (text colour, highlight colours) needs an explicit decision:
  drop it, or store it in a compatible extension. This is tracked in the editor spec.
- Existing `.html` notes need a one-time import path.
- Canvas pages stay as separate `.canvas` JSON files inside the vault.
