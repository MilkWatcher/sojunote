# Decisions

This folder holds **architecture decision records** (ADRs). An ADR is a short page that records one
big choice: the situation, the options, what was chosen, and what follows from it. When you later
wonder "why is it done this way?", the answer is here.

## Index

| # | Decision | Status |
|---|----------|--------|
| [0001](0001-markdown-vault.md) | Store notes as a Markdown vault | Accepted |
| [0002](0002-plain-markdown-editor.md) | Edit notes as Markdown text ("source mode") in `QPlainTextEdit` with a syntax highlighter | Proposed — awaiting owner review |
| [0003](0003-pyside6.md) | Build the new app on PySide6 (Qt 6); `pad.py` stays on PyQt5 until parity | Proposed — awaiting owner review |
| [0004](0004-core-ui-split.md) | Split the code into a Qt-free `core` and thin `ui` / `ai` / `server` front ends; the SQLite index is a disposable cache | Proposed — awaiting owner review |
| [0005](0005-ai-via-mcp.md) | Connect AI through an MCP server first; in-app assistant later; embeddings only if needed; AI writes need permission | Proposed — awaiting owner review |
| [0006](0006-json-canvas.md) | Store canvases as JSON Canvas 1.0, with freehand strokes in a sidecar file | Proposed — awaiting owner review |

## Statuses

| Status | Meaning |
|--------|---------|
| Proposed — awaiting owner review | Written up with evidence, not yet agreed by the owner. Work may follow it, but it can still change. |
| Accepted | Agreed. Code follows it. |
| Superseded by NNNN | Replaced by a later decision. Kept for history; never deleted. |

To accept a proposed ADR, change its **Status** line to `Accepted` and update this table in the same
commit.

## Writing a new ADR

Copy this template into `NNNN-short-name.md`, using the next free number:

```markdown
# NNNN — Title as a decision ("Store X as Y")

- **Status:** Proposed — awaiting owner review
- **Date:** YYYY-MM-DD

## Context
What is the situation, and what forces the choice? Facts, with sources.

## Options considered
| Option | Good | Bad |
|--------|------|-----|

## Decision
What was chosen, stated plainly.

## Consequences
What becomes easier, what becomes harder, and what must happen next.
```

Rules of thumb:

- One decision per ADR.
- Every factual claim has a source (a link, a measurement, or a line in `pad.py`). If something is
  not verified, say so.
- Don't rewrite an accepted ADR to change the decision. Write a new one that supersedes it.
