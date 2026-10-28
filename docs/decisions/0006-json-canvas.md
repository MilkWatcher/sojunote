# 0006 — Store canvases as JSON Canvas 1.0, with strokes in a sidecar file

- **Status:** Proposed — awaiting owner review
- **Date:** 2026-10-26

## Context

`pad.py` saves canvas pages as `.canvas` files in its own format (read from
[pad.py:712](../../pad.py#L712)–[786](../../pad.py#L786) and [pad.py:923](../../pad.py#L923)):

```json
{"type": "canvas",
 "items": [
   {"kind": "text",   "x": 12.5, "y": 40.0, "w": 220, "h": 160, "bg": "#1e2030", "html": "<full Qt HTML document>"},
   {"kind": "image",  "x": 0.0, "y": 0.0, "w": 600, "h": 400, "path": "C:/somewhere/pic.png"},
   {"kind": "stroke", "color": "#e0e0e0", "width": 3, "pts": [[x, y], ...]}
 ]}
```

Problems with it (all verified in research):

- Card text is **Qt HTML**, not Markdown, so the link parser, search and AI cannot read it cleanly.
- Image paths are **absolute paths** from the original machine; when the file is gone the image is
  embedded as base64 instead.
- There are **no ids and no edges** (connections between cards).
- Items are saved **topmost first** (`scene.items()`), and reloading adds them back in that order, so
  **card stacking order flips on every save and reload** ([pad.py:924](../../pad.py#L924)).
- Coordinates are floats.

**JSON Canvas 1.0** is an open format created by Obsidian for exactly this kind of page
([spec](https://jsoncanvas.org/spec/1.0/), version 1.0, 2024-03-11). Its key rules:

- Top level: `{"nodes": [...], "edges": [...]}`.
- Every node has `id`, `type` and **integer** `x`, `y`, `width`, `height`; `color` is optional.
- Node types: `text` (Markdown in `text`), `file` (a path in `file`, optional `subpath`), `link`
  (a `url`), `group` (optional `label` and background).
- Edges have `id`, `fromNode`, `toNode`, and optional sides, end shapes (`fromEnd` defaults to `none`,
  `toEnd` to `arrow`), `color` and `label`.
- Colours are hex strings like `"#FF0000"` or presets `"1"`–`"6"`.
- "Nodes are placed in the array in ascending order by z-index": the first node is drawn at the
  bottom.
- **There is no node type for freehand strokes.** The spec says nothing about extra fields (a search
  of the spec text for "additional", "extra", "unknown", "extend" and "custom" found nothing).
  Whether Obsidian keeps unknown fields when it re-saves a canvas is **not verified**.

## Options considered

| Option | Good | Bad |
|--------|------|-----|
| Keep the `pad.py` format | No converter | HTML card text; absolute paths; no edges; z-order bug; no other app can open it |
| **JSON Canvas 1.0 + strokes in a sidecar file** | Opens in Obsidian; card text is Markdown that search, links and AI can read; edges and groups come free; strokes stay editable | Two files per canvas; other apps won't show the strokes |
| JSON Canvas with strokes as extra fields inside the `.canvas` file | One file | Legal only because the spec is silent; may be lost if Obsidian re-saves the file (not verified) |
| JSON Canvas with strokes exported to an SVG/PNG `file` node | Strokes visible in other apps | Strokes stop being editable |

## Decision

1. **New canvases are JSON Canvas 1.0** `.canvas` files inside the vault.
2. **Freehand strokes go in a sidecar file** next to the canvas: `Planning.canvas` →
   `Planning.strokes.json`. If the sidecar is missing, the canvas still loads (just without strokes).
   The sidecar's exact shape is set in the canvas spec (M11); a starting point is a version number
   plus a list of strokes, each with an id, colour, width and a list of points in canvas coordinates.
3. **Images become `file` nodes** with a **vault-relative** path using `/`, and the image file is
   copied into the vault's `attachments/` folder. No base64 inside canvas files.
4. **Coordinates and sizes are integers** when saved (round on save).
5. **Nodes are written in ascending z-order** (bottom first), as the spec requires. In Qt this means
   reading items with `scene.items(Qt.SortOrder.AscendingOrder)`, which was verified (in PyQt5) to
   return the first-added item first, the reverse of the default.
6. **Legacy `pad.py` canvases need a converter** (M11), which writes a new file and never changes the
   old one:

   | `pad.py` item | JSON Canvas |
   |---------------|-------------|
   | `text` card, `html` body, `bg` colour | `text` node; body converted from Qt HTML to Markdown; `bg` → `color` (hex) |
   | `image` with `path` or `b64` | image file copied (or decoded) into `attachments/`; `file` node with the vault-relative path |
   | `stroke` with `color`, `width`, `pts` | an entry in `<name>.strokes.json` |
   | float `x`, `y` | rounded integers |
   | missing ids | new unique ids |
   | topmost-first order | reversed to ascending z-order |

## Consequences

- **The canvas model is pure Python.** Loading, saving, validation and most of the converter live in
  `core/canvas_model.py` and are unit-tested without Qt ([ADR 0004](0004-core-ui-split.md)). Turning
  card HTML into Markdown needs Qt or an HTML parser; that step is designed in M11 and is
  **not yet verified**.
- **Cards can point at real notes.** A `file` node can reference a `.md` note, and the link index can
  treat it as a link from the canvas, which serves the vision's "one system, not two apps".
- **Edges are new.** `pad.py` has no connections between cards; the canvas spec adds them.
- **Renaming or moving a canvas must move its sidecar too.** The vault's rename function handles both.
  Other apps (such as Obsidian) will not know to do this.
- **Other apps see the canvas without the ink.** Exporting strokes to an image for them is a possible
  later feature, not part of this decision.
- **Colour presets "1"–"6"** are left to each app by the spec, so their exact shades come from
  `ui/theme.py`.
- **Atomic saves** apply to `.canvas` and `.strokes.json` like any other vault file. `pad.py`'s canvas
  autosave swallows every error ([pad.py:1065](../../pad.py#L1065)); the new one reports them
  ([architecture: errors](../03-architecture.md#7-error-handling-policy)).
