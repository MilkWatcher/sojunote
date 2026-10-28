# Feature: Canvas pages

## Summary

A canvas is a page type that is an endless board instead of a line of text, like Milanote. You
place **cards** (Markdown text), **notes and images** from the vault, **web links**, and
**groups** (labelled boxes around other cards), connect them with arrows, and draw on top with
freehand ink.

Canvases are saved in the open **JSON Canvas 1.0** format (`.canvas`), the same format Obsidian
uses, so a sojunote canvas opens in Obsidian too
([ADR 0006](../decisions/0006-json-canvas.md)). Freehand ink has no place in that format, so it goes in a small
file next to the canvas (a **sidecar** file).

pad.py already has a canvas tab ([pad.py:624–1081](../../pad.py#L624)). It works, but it has
several bugs that lose data. This spec rebuilds the canvas in the new app and turns each of those
bugs into a rule and a test.

## Milestone(s)

- **M11 Canvas v2.** Depends on **M2** (vault and atomic save), **M4** (app shell, theme) and
  **M7** (file operations, legacy HTML import). Opening note cards by name uses the **M8**
  link resolver.
- After M11 the new app reaches parity with pad.py, and pad.py is retired.
- M11 is the biggest milestone. Build it in stages and stop after any stage with something that
  works. If it runs past three weeks, split it at stage 3 (the [roadmap](../05-roadmap.md) owns
  milestone IDs).

| Stage | What you build | Where |
|-------|----------------|-------|
| 1 | Canvas model: load/save JSON Canvas + strokes sidecar, round-trip tests | `sojunote/core/canvas_model.py` (pure Python) |
| 2 | Legacy converter from pad.py's format | core (JSON part) + the M7 HTML importer |
| 3 | Read-only view: draw nodes, edges, strokes; pan and zoom | `sojunote/ui/canvas_view.py` |
| 4 | Tools and undo commands: select, move, card, connect, group, image, draw, erase | `ui/canvas_view.py` |
| 5 | Autosave, open notes/links from cards, polish | `ui/canvas_view.py` |

## User stories

- As a thinker, I press `Ctrl+Shift+N`, get a new canvas, and start placing cards at once,
  without a "Save as" dialog first.
- As a writer, I drop a vault note onto a canvas as a card and open it from there, so my board
  and my notes are one system.
- As a planner, I connect cards with labelled arrows and box related cards into a group.
- As a sketcher, I draw over the board and my ink comes back exactly the same next time.
- As a user, I can undo any change, and nothing I do on a canvas is lost when I close it, even
  if I never pressed `Ctrl+S`.
- As a pad.py user, I convert my old canvases and get a clear list of anything that couldn't be
  carried over.

## Behaviour

### Node types (JSON Canvas 1.0)

A **node** is one thing on the board. Every node has an `id`, a `type`, an integer position
(`x`, `y`) and size (`width`, `height`), and an optional `color`.

| Type | Holds | How it looks | Double-click or `Ctrl+Click` |
|------|-------|--------------|------------------------------|
| `text` | `text`: Markdown | A card showing the Markdown in source mode, styled by the same highlighter as the editor ([ADR 0002](../decisions/0002-plain-markdown-editor.md)) | Double-click edits the text |
| `file` → note (`*.md`) | `file`: vault-relative path, optional `subpath` (`#Heading`) | A card with the note's name (a preview of its first lines is a stretch goal) | Opens the note in a tab (at the heading if `subpath` is set — stretch) |
| `file` → image | `file`: path such as `attachments/photo.png` | The image, scaled to the node's size | Nothing extra (select/move like any node) |
| `file` → other | `file`: path | A card with the file name | Opens the file with the system's default app — stretch |
| `link` | `url` | A card showing the URL | Opens the URL in the browser |
| `group` | optional `label`, `background`, `backgroundStyle` | A labelled box drawn behind other nodes | Double-click the label to rename |

Rules:

- **A file node whose file is missing** (renamed or deleted outside the app) is drawn as a
  placeholder ("Missing: attachments/photo.png") and **kept in the file**. It is never silently
  dropped. pad.py drops such images on load and the next autosave erases them for good
  ([known issue](../known-issues.md#canvas-image-absolute-path)).
- **`[[wikilinks]]` inside a text card** can be followed with `Ctrl+Click`, exactly as in the
  editor.
- **Cards can be resized** by dragging the bottom-right corner, because the format stores
  `width` and `height`. (pad.py's cards are fixed at 220×160 and ignore the saved size.)
- **Group membership.** The spec calls a group "a visual container for nodes within it" but does
  not say how membership is stored. sojunote's rule: moving a group also moves every node whose
  rectangle lies **fully inside** the group's rectangle at the moment the drag starts. This is a
  sojunote choice, not part of the spec.

### Edges

An **edge** is an arrow from one node to another.

- Required: `id`, `fromNode`, `toNode` (node ids).
- Optional: `fromSide` / `toSide` (`top`, `right`, `bottom`, `left`), `fromEnd` (default
  `none`), `toEnd` (default `arrow`), `color`, `label`.
- When you connect two nodes, sojunote stores the sides nearest to each other. If a file has no
  sides, sojunote picks the nearest sides when drawing.
- An edge from a node to itself is not allowed (the connect tool refuses it).
- Deleting a node also deletes its edges, **in the same undo step**, so one undo restores both.
- An edge whose `fromNode` or `toNode` doesn't exist (a damaged or hand-edited file) is not
  drawn, but it is **kept and written back** on save, and the status bar says how many such edges
  were found.
- Double-click an edge to edit its label.

### Colours

- A colour is either a hex string such as `"#FF0000"` or a preset `"1"`–`"6"`: red, orange,
  yellow, green, cyan, purple.
- The spec leaves the exact preset shades to each app. sojunote defines them once, in
  `ui/theme.py`, so they match the dark theme.
- The colour picker offers the six presets first (they look right in both Obsidian and
  sojunote), then "Custom…" for hex.
- A colour value sojunote doesn't recognise is drawn with the default colour and **written back
  unchanged**.

### Z-order, coordinates, ids

- **Z-order** (which item is drawn on top) is the order of the `nodes` array: the spec says
  nodes are placed "in ascending order by z-index", so the first node is at the bottom. sojunote
  keeps the model's list in that order and saves it in that order. "Bring to front" moves a node
  to the end of the list; "Send to back" moves it to the start.
- A new group is inserted **before** the nodes it surrounds, so it is drawn behind them.
- **Coordinates are integers** in the file. On screen, positions may be fractional while
  dragging; they are rounded when saved. Negative coordinates are normal (the board extends in
  every direction).
- **Ids** are unique strings. The spec only requires a string. A simple generator is
  `secrets.token_hex(8)` (16 hex characters); check new ids against existing ones.
- **Unknown fields are kept.** If a file contains fields sojunote doesn't know (for example
  added by Obsidian or a future spec version), they are read, kept with the node or edge, and
  written back unchanged. The spec says nothing about extra fields, so preserving them is the
  safest choice.

### Freehand strokes (sidecar)

- Ink is saved in `<name>.strokes.json` next to `<name>.canvas`
  (see [Data & formats](#data--formats)).
- What's saved is the **mouse points you actually drew**, in canvas coordinates. The smooth curve
  is rebuilt from those points on load with the same code that drew it live. This way a stroke
  reloads exactly as drawn. pad.py instead saves Qt's internal curve control points and reloads
  them as straight lines, so strokes come back a different shape
  ([known issue](../known-issues.md#stroke-serialization-shape)).
- The live drawing should also include the last segment up to the final mouse position. (pad.py
  only curves to the midpoint between samples, so its last bit of each stroke may be missing.
  That's a minor point that was not verified visually.)
- Strokes are drawn **above all nodes**, in the order they were drawn (proposed; see open
  questions). Ink is for annotating the board.
- The eraser removes **whole strokes** within 12 px of the pointer (same radius as pad.py). One
  erase gesture (press, drag, release) is **one** undo step.
- Renaming or deleting a canvas inside sojunote renames or deletes its sidecar too.
- If the sidecar is missing, the canvas simply has no ink. If the sidecar exists but can't be
  parsed, show an error, turn off the draw and erase tools for that canvas, and **don't
  overwrite the sidecar**, so nothing more is lost.
- Obsidian ignores the sidecar, so ink is invisible there. That is the accepted cost of keeping
  the `.canvas` file pure JSON Canvas.

### Tools

| Tool | What it does |
|------|--------------|
| Select (default) | Click to select; `Shift`/`Ctrl`+click to add to the selection; drag on empty space for a selection rectangle (rubber band); drag items to move them; drag a card's corner to resize |
| Card | Click to place a new empty text card and start editing it at once |
| Connect | Press on a node, drag to another node, release → new edge |
| Group | Drag a rectangle → new group, behind the nodes it covers |
| Image | Choose an image file → it is copied into the vault's `attachments/` folder and placed as a file node in the middle of the view |
| Note card | Choose a note (the quick switcher list) → a file node pointing at it. Dragging a note from the file panel onto the canvas does the same (stretch) |
| Link | Enter a URL → a link node |
| Draw | Press and drag to draw a stroke with the current colour and width |
| Erase | Press and drag over strokes to remove them |

- Images are copied, never referenced by an absolute path. If a file with that name already
  exists in `attachments/`, add a suffix (`photo-1.png`) instead of overwriting. Large images are
  placed at most 600 px wide (pad.py's rule, [pad.py:909](../../pad.py#L909)); the file itself
  is not resized.
- Adding a card no longer opens a colour dialog first (pad.py does). New cards use the default
  colour; change it from the context menu or toolbar.
- Tools are picked from the canvas toolbar or the command palette. Single-key tool shortcuts are
  an open question (they would clash with typing in cards).

### Editing card text

- Double-click a text card (or press `Enter` with one card selected — proposed) to edit it.
  Click outside the card or press `Esc` to finish (proposed; `Esc` is listed under "Proposed" in
  keybindings.md, not yet part of the keymap).
- While a card is being edited:
  - Keys go to the card's text: typing, `Backspace`, `Delete`, `Ctrl+Z` and so on behave as in
    the editor. (Formatting keys such as `Ctrl+B` are a proposal; see
    [Keybindings](#keybindings).) **`Delete` and `Backspace` never delete the card itself.** pad.py's
    canvas checks for `Delete`/`Backspace` before the card sees the key, so a selected card
    vanishes on the first `Backspace` ([known issue](../known-issues.md#backspace-deletes-card)).
  - Every change to the text marks the canvas modified and (re)starts the autosave timer. pad.py
    never notices typing in a card, so card text is lost on close
    ([known issue](../known-issues.md#canvas-card-text-not-tracked)).
- When editing finishes and the text changed, the canvas pushes **one** "Edit text" undo step
  (old text → new text). So canvas `Ctrl+Z` undoes a whole edit session, while inside the card
  `Ctrl+Z` undoes one typing step at a time.

### Pan and zoom

- Pan: drag with the middle mouse button, or hold `Space` and drag (proposed; only when no card
  text is being edited).
- Zoom: mouse wheel zooms around the pointer, as in pad.py ([pad.py:828](../../pad.py#L828)) and
  the graph view. `Ctrl+=` / `Ctrl+-` zoom around the view centre. "Reset zoom" and "Zoom to
  fit" are in the View menu and command palette.
- Zoom limits: 0.2× to 4×, the same as pad.py.
- No hard edge. pad.py fixes the board to ±5,000 px ([pad.py:795](../../pad.py#L795)). The new
  canvas lets the scene area grow with its contents.
- Pan and zoom are view state, not document changes. They don't mark the canvas modified and
  aren't undoable.

### Undo and redo

Every change to the document goes through a **`QUndoStack`** (Qt's list of undoable commands)
as a **`QUndoCommand`** (one object that knows how to do and undo one change).

| Command | Records | Notes |
|---------|---------|-------|
| Add | New nodes, edges or a stroke | Card, image, note, link, group, connect, draw |
| Remove | Selected nodes **plus their edges**, or erased strokes | Restores everything, including z-order position, on undo |
| Move | Old and new position of **every** item moved in one drag | One step per drag, however many items moved |
| Resize | Old and new size of a node | |
| Edit text | Old and new Markdown of a card | Pushed when editing finishes |
| Edit edge label / group label | Old and new text | |
| Set colour | Old and new colour of each selected item | |
| Reorder | Old and new z-order position | Bring to front / send to back |

Rules learned from pad.py's canvas bugs. Each one is also an acceptance criterion below.

| Rule | pad.py bug it prevents |
|------|------------------------|
| Typing in a card marks the canvas modified and starts autosave | [canvas-card-text-not-tracked](../known-issues.md#canvas-card-text-not-tracked) |
| `Delete` removes selected items **only** when no card text is being edited; `Backspace` in a card never deletes the card | [backspace-deletes-card](../known-issues.md#backspace-deletes-card) |
| Dragging an item that wasn't selected yet is recorded (undoable, marks modified) | [drag-unselected-not-recorded](../known-issues.md#drag-unselected-not-recorded) |
| Undo and redo mark the canvas modified, so an undone change is saved too | [canvas-undo-not-persisted](../known-issues.md#canvas-undo-not-persisted) |
| Z-order survives save and reload | [canvas-zorder-flips](../known-issues.md#canvas-zorder-flips) |
| Strokes reload exactly as drawn | [stroke-serialization-shape](../known-issues.md#stroke-serialization-shape) |
| Images are stored vault-relative, copied into `attachments/` | [canvas-image-absolute-path](../known-issues.md#canvas-image-absolute-path) |
| Creating a stroke cannot crash the app; a test constructs one | [stroke-setbrush-crash](../known-issues.md#stroke-setbrush-crash) |
| `Ctrl+Z` has exactly one owner at a time (no duplicate window-wide binding) | [canvas-undo-shortcut-ambiguous](../known-issues.md#canvas-undo-shortcut-ambiguous) |

### Saving: autosave and atomic writes

- `Ctrl+Shift+N` creates the canvas file in the vault straight away (an untitled name following
  the vault's naming rules), so **autosave works from the first change**. pad.py's canvas
  autosave does nothing until the first "Save as".
- Autosave runs about **2 seconds** after the last change (pad.py's interval). `Ctrl+S` saves
  immediately.
- Saving order: build the complete JSON text in memory first, then write it with the vault's
  **atomic save** (write a temporary file in the same folder, flush, then `os.replace` it over the
  real file). If building the text fails, the old file is untouched. pad.py opens the file for
  writing first, so a failure leaves an empty file
  ([known issue](../known-issues.md#write-truncates-before-content)).
- The `.canvas` file and the sidecar are two separate atomic writes. A crash between them can
  leave new nodes with old ink or the reverse. That is acceptable because strokes don't refer to
  nodes.
- A failed save is **shown** (status bar message with the reason), the tab keeps its "modified"
  marker, and autosave tries again on the next change. It is never swallowed silently
  ([known issue](../known-issues.md#autosave-silent-except)).
- After a successful save, mark the undo stack clean (`QUndoStack.setClean()`), so "modified"
  means exactly "differs from what's on disk".
- Closing a canvas tab with unsaved changes saves it first (autosave means there is no
  "Discard"). Then the tab's timer is stopped and the widget is deleted, so a closed tab can't
  write later ([known issue](../known-issues.md#closed-tabs-never-deleted)).
- Images are files referenced by path, so saving never re-encodes image data. pad.py re-encodes
  some images on every autosave
  ([known issue](../known-issues.md#canvas-autosave-full-serialize)).
- If the `.canvas` file changes on disk while it is open (for example edited in Obsidian), the
  M7 file watcher reports it. With no unsaved changes, reload. With unsaved changes, ask.

### Converting pad.py canvases

pad.py writes its own format, not JSON Canvas (see [pad.py:923](../../pad.py#L923)):

```json
{"type": "canvas", "items": [
  {"kind": "text",   "x": 10.5, "y": 20.0, "w": 220, "h": 160, "bg": "#1e2030", "html": "<!DOCTYPE HTML ...>"},
  {"kind": "image",  "x": 0.0, "y": 0.0, "w": 600, "h": 400, "path": "C:/Users/.../photo.png", "b64": "..."},
  {"kind": "stroke", "color": "#e0e0e0", "width": 2, "pts": [[0.0, 0.0], [3.0, 1.5]]}
]}
```

(`b64` appears only when the image's path didn't exist at save time.)

The converter, step by step:

1. **Detect** a legacy file: top-level `"type": "canvas"` with an `"items"` list and no
   `"nodes"`.
2. **Reverse the item order.** pad.py saved `scene.items()`, which is topmost-first; JSON Canvas
   wants bottom-first.
3. **text → `text` node.** `x`, `y` rounded to integers; size 220×160 (pad.py's fixed card size);
   `bg` → `color` as hex. The `html` body is converted to Markdown, which is **lossy** (below).
4. **image → `file` node.** If `path` exists, copy the file into `attachments/`; else if `b64` is
   present, decode it and save it as a PNG in `attachments/`; else create the node pointing at
   the original file name and report it as missing. Keep `w`, `h`.
5. **stroke → sidecar.** `color` and `width` carry over. The saved `pts` are Qt's path elements
   including curve control points, not the original mouse samples, so the original curve can't
   be recovered. Treat the points as a polyline. The result matches what pad.py itself would
   draw after reloading.
6. **Generate ids** for every node and stroke. There are no edges to convert (pad.py has none).
7. **Write** the new `.canvas` and `.strokes.json` into the vault with the atomic save. **Never
   modify the legacy file.** If the target name exists, add a suffix.
8. **Report** what was lost or changed: a list shown to the user (cards whose formatting was
   simplified, missing images, number of strokes converted).

**HTML card bodies → Markdown is lossy.** A pad.py card body is a full Qt rich-text HTML
document. Things to know:

- Text colour, font family and font size have no Markdown form and are dropped. A highlight
  could become `==text==` ([ADR 0002](../decisions/0002-plain-markdown-editor.md)), but Qt's
  `toMarkdown()` doesn't produce that. A converter would have to spot the background colour
  itself.
- pad.py's formatting commands only act on note tabs: `current_editor()` returns `None` on a
  canvas ([pad.py:1215](../../pad.py#L1215)). So card bodies mostly hold plain text, plus any
  rich text pasted into them. In notes, pad.py's "headings" are not real headings. They are
  spans with a bigger font size and bold weight, set by `set_heading`
  ([pad.py:1771](../../pad.py#L1771)). Converted with Qt 5.15.2's `toMarkdown()` on the Windows
  platform, such a heading came out as `**Big title**` (bold), not a `#` heading (verified by
  running it).
- Qt 5.15.2's `toMarkdown()` writes underline as `_text_` (which reads back as italic) and
  escapes nothing, and on the offscreen platform it drops bold and italic entirely because that
  platform has no fonts. If you use Qt for this step, run it on the normal Windows platform.
- `core/` must not import Qt ([ADR 0004](../decisions/0004-core-ui-split.md)). So either convert HTML with Python's built-in
  `html.parser` in core, or put the HTML step in a UI-side import module. **Reuse whatever the M7
  legacy `.html` note import uses.** It is the same problem, so solve it once.

## Keybindings

From [keybindings.md](../keybindings.md) (the single source of truth):

| Key | Action on a canvas |
|-----|--------------------|
| `Ctrl+Shift+N` | New canvas |
| `Ctrl+S` | Save now (autosave also runs) |
| `Ctrl+W` | Close the tab (saves first if modified) |
| `Ctrl+Z` / `Ctrl+Shift+Z` | Canvas undo / redo, handled by the canvas only while it has focus. No duplicate global binding |
| `Delete` | Remove selected items, only when no card text is being edited |
| `Ctrl+=` / `Ctrl+-` | Zoom in / out |
| `Ctrl+Click` on a `[[link]]` in a card, or on a note/link node | Follow it |
| `Ctrl+P` | Command palette (tools, bring to front, send to back, zoom to fit, reset zoom) |

While a card is being edited, `Ctrl+Z` / `Ctrl+Shift+Z` go to the card's own text undo, not to
the canvas stack (see [Editing card text](#editing-card-text)).

Flagged for review. Most of these are listed under "Proposed, awaiting owner review" in
keybindings.md, but none is part of the keymap yet:

- `Ctrl+B`, `Ctrl+I`, `Ctrl+Shift+H`, `Ctrl+E`, `Ctrl+K` as formatting **inside a card being
  edited**. keybindings.md gives these the "Note" scope, which disables them on a canvas tab, so
  using them in cards means changing their scope to "Page decides". This one is not yet in
  keybindings.md's proposed list.
- `Esc` to stop editing a card and to clear the selection.
- `Enter` to start editing the selected card.
- Hold `Space` + drag to pan.
- `Backspace` as a second "remove selected items" key (many board apps do this; the keymap only
  lists `Delete`). If added, the same "not while editing text" rule applies.
- `Ctrl+Y` as canvas redo: the keymap lists it for the text editor only.
- Single-letter tool keys (`V` select, `C` card, and so on) would clash with typing. Leave them out
  unless they're only active when no card is being edited.

## Data & formats

### `.canvas` (JSON Canvas 1.0)

Field names checked against <https://jsoncanvas.org/spec/1.0/> (spec dated 2024-03-11). Example:

```json
{
  "nodes": [
    {"id": "a1b2c3d4e5f60718", "type": "group", "x": -40, "y": -60, "width": 600, "height": 360,
     "label": "Ideas", "color": "6"},
    {"id": "0f1e2d3c4b5a6978", "type": "text", "x": 0, "y": 0, "width": 240, "height": 160,
     "text": "# Plan\nLink to [[Roadmap]]", "color": "4"},
    {"id": "9a8b7c6d5e4f3021", "type": "file", "x": 300, "y": 0, "width": 240, "height": 120,
     "file": "Projects/Roadmap.md", "subpath": "#Milestones"},
    {"id": "1122334455667788", "type": "file", "x": 0, "y": 200, "width": 300, "height": 200,
     "file": "attachments/photo.png"},
    {"id": "8877665544332211", "type": "link", "x": 320, "y": 200, "width": 240, "height": 80,
     "url": "https://jsoncanvas.org/"}
  ],
  "edges": [
    {"id": "e1e2e3e4e5e6e7e8", "fromNode": "0f1e2d3c4b5a6978", "fromSide": "right",
     "toNode": "9a8b7c6d5e4f3021", "toSide": "left", "toEnd": "arrow", "label": "details"}
  ]
}
```

| Field | Where | Required | Values |
|-------|-------|----------|--------|
| `nodes`, `edges` | top level | optional | arrays |
| `id`, `type`, `x`, `y`, `width`, `height` | every node | yes | `type` is `text`, `file`, `link` or `group`; numbers are integers (pixels) |
| `color` | node, edge | optional | hex `"#RRGGBB"` or preset `"1"`–`"6"` |
| `text` | text node | yes | Markdown |
| `file` | file node | yes | path |
| `subpath` | file node | optional | starts with `#` |
| `url` | link node | yes | URL |
| `label`, `background`, `backgroundStyle` | group node | optional | `backgroundStyle`: `cover`, `ratio`, `repeat` |
| `id`, `fromNode`, `toNode` | edge | yes | node ids |
| `fromSide`, `toSide` | edge | optional | `top`, `right`, `bottom`, `left` |
| `fromEnd`, `toEnd` | edge | optional | `none` or `arrow`; defaults `none` and `arrow` |
| `label` | edge | optional | text |

sojunote conventions on top of the spec:

- `file` paths are **vault-relative with `/` separators** (`attachments/photo.png`), never
  absolute. The spec only says "the path to the file within the system" and doesn't say what it
  is relative to. Vault-relative matches Obsidian's link convention, but how Obsidian itself
  writes canvas file paths is **not yet verified** — check with a canvas made in Obsidian.
- Files are UTF-8 with `\n` line endings. Write with an indent (for example 2 spaces) so git
  diffs are readable. (pad.py writes one long line.)
- Empty `nodes` / `edges` are written as `[]` rather than left out, for simplicity. Both are
  valid.

### `<name>.strokes.json` (sojunote sidecar)

This is a sojunote format, not part of any spec (proposed shape):

```json
{
  "version": 1,
  "strokes": [
    {"id": "5f4e3d2c1b0a9988", "color": "#e0e0e0", "width": 2,
     "points": [[10.0, 12.5], [14.0, 15.0], [20.5, 19.0]]}
  ]
}
```

- `points` are the raw mouse samples in canvas coordinates (the same coordinate space as node
  `x`/`y`), rounded to one decimal place to keep the file small.
- Strokes are listed in drawing order (first drawn = bottom).
- `version` lets a future format change be detected instead of misread.

### Where the model lives

- `core/canvas_model.py` holds the canvas as plain Python data (nodes, edges, strokes, unknown
  extra fields) and does load and save. It has no Qt imports and is fully unit-tested.
- The UI keeps one graphics item per node, edge and stroke, mirroring the model.
- **Save from the model, not by walking the scene.** The model's node list *is* the z-order.
  pad.py's z-order flip came from saving `scene.items()`, which Qt returns topmost-first by
  default (confirmed in Qt's docs and by a test on this machine). If you ever do need scene
  order, `scene.items(Qt.AscendingOrder)` returns bottom-first.

## Implementation notes

Pointers, not a solution. You write the code.

### Graphics classes

- `QGraphicsScene` holds items, `QGraphicsView` shows them with pan and zoom. pad.py's canvas is
  a working example of both ([pad.py:789](../../pad.py#L789)).
- **Card text.** pad.py embeds a whole `QTextEdit` widget per card through a
  `QGraphicsProxyWidget`. An alternative is `QGraphicsTextItem` with
  `setTextInteractionFlags(Qt.TextEditorInteraction)`. Its `document()` is a `QTextDocument`, so
  the same Markdown `QSyntaxHighlighter` from the editor can be attached. Which is lighter with
  hundreds of cards is **not yet measured**. Try `QGraphicsTextItem` first.
- **Is a card being edited?** `QGraphicsScene.focusItem()` returns the item that has keyboard
  focus. In a PyQt5 test, it returned the `QGraphicsTextItem` while that item was being edited,
  and `None` after `clearFocus()`. If it is a card's text, don't treat `Delete` as "remove
  items". This is the same fix direction as for pad.py's Backspace bug.
- **Strokes.** `QGraphicsPathItem` with a `QPainterPath`. pad.py crashed because it passed a bare
  `Qt.NoBrush` enum to `setBrush`, which PyQt5 5.15.11 rejects with `TypeError`; wrapping it as
  `QBrush(Qt.NoBrush)` works ([pad.py:769](../../pad.py#L769)). Whether PySide6 accepts the bare
  enum is **not yet verified**. Write a tiny test that constructs a stroke item either way.
- **Edges.** One `QGraphicsPathItem` per edge (a line or curve plus an arrow head) is fine at
  canvas sizes. When a node moves, update only the edges attached to it. Keep a dict from node id
  to its edges.
- **Moves.** Record positions for **all items that actually moved** when the drag ends, not
  "what was selected before the click". pad.py snapshots the selection before Qt processes the
  click, so a card grabbed without being selected first isn't in the snapshot
  ([pad.py:849](../../pad.py#L849)). Either snapshot after the base class has handled the press,
  or track position changes per item with `itemChange` and `ItemPositionHasChanged` (requires the
  `ItemSendsGeometryChanges` flag).
- **Wheel zoom** around the pointer: `setTransformationAnchor(QGraphicsView.AnchorUnderMouse)`,
  as at [pad.py:799](../../pad.py#L799).

### Undo framework

- In Qt 6 (and so PySide6), `QUndoStack` and `QUndoCommand` are in the **Qt GUI** module, i.e.
  `from PySide6.QtGui import QUndoStack, QUndoCommand`. pad.py imports them from `QtWidgets`,
  which is where Qt 5 had them. Source: <https://doc.qt.io/qt-6/qundostack.html>.
- `push(cmd)` calls the command's `redo()` straight away, so put the "do" code in `redo()` only.
- `indexChanged(int)` fires on push, undo and redo. `cleanChanged(bool)` fires when the stack
  enters or leaves the clean state. `setClean()` marks the current state as saved (Qt docs, same
  page). Connecting one of these to "mark modified + restart autosave" is the single place that
  catches every change. That fixes the "undo isn't saved" bug by construction.
- Loading a file should leave the stack clean and the tab unmodified. Check that `clear()` on
  load doesn't flip your "modified" flag.
- `beginMacro()` / `endMacro()` group several commands into one undo step (for example "delete
  node + its edges", or one erase gesture).
- Commands that merge: if a command's `id()` isn't -1 and matches the previous command's id, the
  stack calls `mergeWith()`. Useful later for nudging with arrow keys; not needed at first.
- Keep commands small and dumb: each one changes the model and updates the matching graphics
  items. Undo the exact reverse, including the item's position in the z-order list.

### Keyboard focus and shortcuts

- [keybindings.md](../keybindings.md) makes `Ctrl+Z` / `Ctrl+Shift+Z` **widget-owned**. The
  canvas has its own shortcut, active only while the canvas has focus, and there is **no
  window-level Undo binding**. `ui/keymap.py` lists the keys with their owner so the uniqueness
  test sees them, but it creates no window action for them. pad.py's problem was two bindings
  for the same key ([pad.py:812](../../pad.py#L812) and the Edit menu at
  [pad.py:1241](../../pad.py#L1241)).
- **Checked in PyQt5 (Qt 5.15.2), not yet on Qt 6:** while a `QGraphicsTextItem` card was being
  edited, `Ctrl+Z` undid the card's typing. Neither a canvas `QShortcut` (context
  `Qt.WidgetWithChildrenShortcut`) nor a window `QAction` fired. With no card being edited, the
  canvas shortcut fired. So the card's own text undo wins by itself. Repeat this check on
  PySide6 early in stage 4.

### What's tricky

- The many small states: which tool is active, what is selected, whether a card is being edited,
  whether a drag is in progress. Write them down as a short table before coding.
- Keeping model and graphics items in step through every undo and redo.
- Rounding to integers on save without nodes creeping by a pixel on each save. (Round only when
  writing; don't write rounded values back into the live positions.)
- Smoothing strokes the same way live and on reload: one function, used in both places.
- Not marking the canvas modified during load.

## Performance budget

Targets. None of these are measured yet for the new canvas. Check them with a generated canvas
in stage 5.

| What | Target |
|------|--------|
| Open a canvas with 500 nodes, 300 edges, 200 strokes | < 500 ms |
| Pan and zoom with 500 nodes | Smooth: each frame < 16 ms |
| Mouse move while drawing a stroke | Only extends the current stroke; never walks all items |
| Erasing | Uses the scene's spatial lookup (`scene.items(shape)`), not a loop over every stroke |
| Autosave (build JSON + atomic write), 500 nodes | < 50 ms on the UI thread; never re-encodes image data |
| Autosave frequency | Debounced: ~2 s after the last change; never per mouse move or keystroke |
| Typing in a card | Same rule as the editor: no per-keystroke work that walks the whole canvas |

For comparison, pad.py re-encodes some images on every autosave: about 10 ms for a plain
600×400 image and about 28 ms for a photo-like one, so ten such images cost about 250 ms per
save ([known issue](../known-issues.md#canvas-autosave-full-serialize)).

## Acceptance criteria

Core (pytest, no Qt):

- [ ] Loading then saving the example `.canvas` above produces equal JSON (same nodes, same
      order, same edges, same fields).
- [ ] Unknown fields on nodes, edges and the top level survive load → save unchanged.
- [ ] Saved `x`, `y`, `width`, `height` are always integers.
- [ ] The saved `nodes` order equals the z-order (first = bottom); "bring to front" moves a node
      to the end.
- [ ] A file node pointing at a missing file loads, and is saved back unchanged.
- [ ] An edge pointing at a missing node is kept on save.
- [ ] Strokes: save → load gives the same points, colours and widths; rebuilding the smoothed
      path from those points gives the same path elements both times.
- [ ] A missing sidecar loads as "no strokes"; a corrupt sidecar raises a clear error and is not
      overwritten.
- [ ] The legacy converter turns a sample pad.py canvas (text, image with path, image with
      `b64`, stroke) into a valid JSON Canvas + sidecar, with item order reversed, integer
      coordinates, images copied into `attachments/`, and a report of losses. The legacy file is
      unchanged afterwards.
- [ ] Saving writes through the atomic save: if building the JSON raises, the existing file is
      byte-for-byte unchanged.
- [ ] `core/` imports no Qt module.

UI (manual or pytest-qt):

- [ ] `Ctrl+Shift+N` creates a `.canvas` file in the vault and opens it; the first change is
      autosaved without any dialog.
- [ ] Constructing a stroke item doesn't raise (smoke test); drawing a stroke works.
- [ ] Typing in a card marks the tab modified and is autosaved within ~2 s.
- [ ] With a card selected **and** being edited, `Backspace` and `Delete` edit the text; the card
      stays.
- [ ] With items selected and no card being edited, `Delete` removes them, and one `Ctrl+Z`
      brings them back with their edges.
- [ ] Dragging an unselected card in one motion is undoable and marks the canvas modified.
- [ ] Undo and redo mark the canvas modified, and the undone state is what ends up on disk.
- [ ] Overlapping cards keep their stacking order across save and reopen (repeat three times).
- [ ] A stroke looks the same after closing and reopening the canvas.
- [ ] Inserting an image copies it into `attachments/` and stores a vault-relative path; moving
      the original image afterwards changes nothing.
- [ ] `Ctrl+Z` on a focused canvas undoes once; no "Ambiguous shortcut overload" message is
      printed.
- [ ] Double-click / `Ctrl+Click` on a note node opens the note; on a link node opens the
      browser; `Ctrl+Click` on a `[[link]]` inside a card follows it.
- [ ] Connecting two nodes creates an edge with an arrow; deleting one node removes the edge in
      the same undo step.
- [ ] Moving a group moves the nodes fully inside it.
- [ ] Making the `.canvas` file read-only and editing shows a save error in the status bar; the
      tab stays marked modified.
- [ ] Closing a modified canvas tab saves it, and no write happens after the tab is gone.
- [ ] A canvas made in sojunote opens in Obsidian with its cards, groups and edges (manual check,
      if Obsidian is available).

## Out of scope

- Real-time collaboration on canvases (M14 revisits collab).
- Link previews (fetching page titles or thumbnails for link nodes).
- Rendering group background images (`background` is preserved, not drawn).
- Exporting ink as SVG or PNG so Obsidian can show it (a possible later feature).
- Copy and paste between canvases, alignment guides, snapping to a grid.
- Rich text in cards beyond Markdown (colours, fonts) — same decision as the editor
  ([ADR 0002](../decisions/0002-plain-markdown-editor.md)).
- Rendering PDFs or other file types inside file nodes.

## Open questions

1. **Strokes above all nodes, or interleaved with them?** This spec draws ink on top. Storing a
   z-position per stroke would allow interleaving, at the cost of a more complex format.
2. **Mouse wheel: zoom or pan?** This spec keeps pad.py's wheel-zooms. Touchpad users often
   expect wheel = pan and `Ctrl`+wheel = zoom.
3. Add `Esc`, `Enter`, `Space`+drag, `Backspace` and `Ctrl+Y` to [keybindings.md](../keybindings.md)
   for the canvas?
4. Should `[[links]]` in text cards and note file nodes count as links for backlinks (M8) and the
   graph (M10)?
5. How does Obsidian write `file` paths in canvases it creates, and does it keep unknown fields
   when it re-saves a canvas? Both are unverified; check with real Obsidian files.
6. Which preset shades should `"1"`–`"6"` use in the dark theme?
7. `QGraphicsTextItem` or proxy-wrapped text widgets for cards? Decide after a quick measurement
   with a few hundred cards.
