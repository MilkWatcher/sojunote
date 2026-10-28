# Current state: a tour of `pad.py`

This page explains how the app works today, so you can read its code with a map in hand.
Everything here was checked against [`pad.py`](../pad.py) at commit `927ca42` (1,850 lines), by
reading the code and by running it on this machine (Python 3.13.14, PyQt5 5.15.11, Qt 5.15.2).
Anything that could not be checked says **not yet verified**.

New words are defined the first time they appear. All of them are also in the
[glossary](glossary.md).

## What `pad.py` is

`pad.py` is a dark, tabbed note editor written with **PyQt5**, the Python bindings for the Qt GUI
toolkit. It has three kinds of tab:

| Tab | What it is for |
|-----|----------------|
| **Text note** | Rich-text editing: bold, colours, headings, lists, tables, images, code blocks with syntax colours |
| **Canvas** | A free-form board with text cards, images and freehand drawing |
| **Collab** | An embedded web page from the separate `collab-poc` experiment (real-time shared editing) |

It is the daily driver today. The [vision](01-vision.md) and the decision records describe the
new app that will replace it. Until the new app reaches parity (after milestone M11), `pad.py`
stays in use. That is why its worst bugs are worth fixing (see [known issues](known-issues.md)).

The window title and the application name are still `"pad"`, not "sojunote"
([pad.py:1184](../pad.py#L1184), [pad.py:1842](../pad.py#L1842)).

## How to run it

The Python interpreter on this machine is **not on PATH**, so call it by its full path from the
repo folder:

```
C:/Users/iphon/AppData/Local/Microsoft/WindowsApps/python3.13.exe pad.py
```

Installed and required: `PyQt5` 5.15.11 (it bundles Qt 5.15.2). Installed and optional:
`PyQtWebEngine` 5.15.7 (only the Collab tab needs it). `pytest` is **not** installed yet.

Startup also tries to launch the collab server in the background (see
[Collab server lifecycle](#5-collab-server-lifecycle)). On this machine `npx` and
`C:\Users\iphon\collab-poc` both exist, so it does start.

## The big picture

`pad.py` is one file. It has three parts, top to bottom:

1. **Constants** (lines 1–225): imports, colours, syntax-highlighting rules, and one big
   stylesheet string.
2. **Widget classes** (lines 227–1176): the editor, dialogs, the canvas and the tab types. A
   **widget** is anything you can see on screen in Qt: a button, a text box, a whole window.
3. **The main window** `Pad` (lines 1181–1837), plus `main()` (1840–1850).

### Who owns what

In Qt, widgets form a tree. A parent owns its children and deletes them when it is deleted. This
tree is the best single picture of the app:

```
QApplication                         main()                          pad.py:1840
└─ Pad (QMainWindow)                 the main window                 pad.py:1181
   ├─ menu bar: File / Edit (+Insert) / View / Format (+Font, Text Color, Highlight)
   ├─ toolbar "Format": B I U, colour swatches, link, code, insert, image, H1-H3, font box
   ├─ status bar (self.status)
   ├─ self._collab_proc               background Node.js process, or None
   └─ self.tabs (QTabWidget) + "+" corner button
      ├─ NoteTab                      one text note                   pad.py:1156
      │  ├─ LineNumberGutter          line numbers (hidden by default)
      │  └─ PadEditor (QTextEdit)     the editor
      │     ├─ _fmt_timer (120 ms)    re-colours code-block backgrounds
      │     └─ document() ← CodeHighlighter colours code inside ``` fences
      ├─ CanvasTab                    one canvas                      pad.py:940
      │  ├─ toolbar: tools, pen colour, pen width, Undo/Redo buttons
      │  ├─ _auto_timer (2000 ms)     autosave
      │  └─ CanvasView (QGraphicsView)
      │     ├─ QGraphicsScene
      │     │  ├─ CanvasTextBox → embedded QTextEdit
      │     │  ├─ CanvasImageItem
      │     │  └─ CanvasStroke
      │     ├─ QUndoStack (AddItemCmd / RemoveItemCmd / MoveItemCmd)
      │     └─ QShortcut Ctrl+Z, QShortcut Ctrl+Shift+Z
      └─ CollabTab                    embedded web page               pad.py:1086
         ├─ thin status bar with a reload button
         └─ QWebEngineView (or a label saying how to install PyQtWebEngine)
```

Dialogs (find & replace, insert table, colour pickers, file pickers, message boxes) are created
when needed and are not part of the permanent tree.

### Module-level layout

| Lines | What is there |
|-------|---------------|
| [1–38](../pad.py#L1-L38) | Imports. The `QWebEngineView` import is wrapped in `try` and sets `_WEBENGINE` to True or False. `_COLLAB_DIR` and `_COLLAB_INDEX` point at `~/collab-poc`. |
| [41–47](../pad.py#L41-L47) | Colour constants: `DARK`, `PANEL`, `BORDER`, `TEXT`, `DIM`, `ACCENT`, `CODE_BG` |
| [50–73](../pad.py#L50-L73) | `HIGHLIGHT_COLORS` (8 entries) and `TEXT_COLORS` (10 entries) |
| [76–79](../pad.py#L76-L79) | `LANGUAGES` list and `LANG_MAP`. A code block's language is stored as the number `100 + index`. |
| [81–161](../pad.py#L81-L161) | `SYNTAX_RULES`: a list of `(regex, colour)` pairs per language, plus aliases (`py`, `js`, `ts`, …). `rust` and `go` are in `LANGUAGES` but have no rules. |
| [163–205](../pad.py#L163-L205) | `QSS`: one stylesheet for the whole app. A **stylesheet** is CSS-like text that sets Qt widget colours, fonts and spacing. |
| [208–220](../pad.py#L208-L220) | `_swatch_icon()`: draws the small coloured squares on the toolbar |
| [617–621](../pad.py#L617-L621) | `_cvs_sep()`: never called anywhere (dead code) |

## The classes

For each class: what it is, the Qt class it extends, where it lives, and the methods worth reading
first.

### `CodeHighlighter(QSyntaxHighlighter)` — [227–282](../pad.py#L227-L282)

Colours code inside ```` ``` ```` fences. A **syntax highlighter** is a Qt helper that Qt calls
once per line (Qt calls a line a **block**) whenever text changes. It changes how text *looks*
without changing the text.

- Read first: `highlightBlock` ([228](../pad.py#L228)). It uses the **block state**, a number Qt
  stores per line, to remember "we are inside a Python code block" from one line to the next
  (state `100 + language index`).
- Opening fences hide the backticks by painting them in the background colour
  ([245–249](../pad.py#L245-L249)). Closing fences are hidden completely ([258–265](../pad.py#L258-L265)).
- Each regex runs on one line at a time, so patterns that span lines (like `"""…"""`) only match
  when both ends are on the same line.

### `PadEditor(QTextEdit)` — [287–477](../pad.py#L287-L477)

The text editor. `QTextEdit` is Qt's rich-text editor: every character can carry its own format
(font, size, colour). `PadEditor` adds:

- **Bracket auto-pairing** in `keyPressEvent` ([340–374](../pad.py#L340-L374)): typing `(` inserts
  `()`, typing `)` before a `)` skips over it, Backspace between `()` deletes both.
- **Clickable checkboxes** in `mousePressEvent` ([376–388](../pad.py#L376-L388)): clicking near
  `☐` swaps it for `☑`.
- **Code-block backgrounds** in `_apply_block_formats` ([307–338](../pad.py#L307-L338)). A
  single-shot 120 ms timer ([294–298](../pad.py#L294-L298)) runs it after you stop typing. This is
  a **debounce**: wait until changes stop for a moment, then do the work once. The method walks
  every line of the document. This is the source of three known issues
  ([undo loop](known-issues.md#block-format-undo-loop),
  [slow open](known-issues.md#block-format-quadratic), [HTML noise](known-issues.md#html-storage-vs-vault)).
- Right-click menus for images and tables ([390–477](../pad.py#L390-L477)).

Read first: `__init__`, `_schedule_fmt`, `_apply_block_formats`, `keyPressEvent`.

### `TableDialog(QDialog)` — [482–498](../pad.py#L482-L498)

A small dialog with two spin boxes: rows (1–30) and columns (1–15).

### `LineNumberGutter(QWidget)` — [503–547](../pad.py#L503-L547)

Draws line numbers to the left of the editor. Hidden by default ([509](../pad.py#L509)); Ctrl+L
shows it. Read `paintEvent` ([522–547](../pad.py#L522-L547)): it starts counting at line 1 every
time it repaints ([531](../pad.py#L531)), which gets slow near the end of long notes.

### `FindReplaceDialog(QDialog)` — [552–612](../pad.py#L552-L612)

Ctrl+H. Read `find_next` ([584–595](../pad.py#L584-L595)), `replace_one` ([597–601](../pad.py#L597-L601))
and `replace_all` ([603–612](../pad.py#L603-L612)). `replace_all` replaces text inside the saved
HTML string, not inside the document. That is the most dangerous bug in the editor
([replace-all-on-html](known-issues.md#replace-all-on-html)).

### Canvas undo commands (`QUndoCommand`) — [624–649](../pad.py#L624-L649)

`AddItemCmd`, `RemoveItemCmd`, `MoveItemCmd`. An **undo command** is an object that knows how to
do one change (`redo`) and how to reverse it (`undo`). The canvas pushes them onto a `QUndoStack`,
Qt's list of undoable steps. These three classes are only 7–8 lines each: a good first read.

### `CanvasTextBox(QGraphicsItem)` — [652–722](../pad.py#L652-L722)

A movable 220×160 card ([654](../pad.py#L654)). The body is a real `QTextEdit` placed inside the
canvas with a `QGraphicsProxyWidget` ([661–675](../pad.py#L661-L675)). A **graphics item** is
something drawn in a `QGraphicsScene`, Qt's container for 2D shapes that can be moved, selected
and zoomed.

Read first: `paint` ([687–710](../pad.py#L687-L710)), `to_dict` and `from_dict`
([712–722](../pad.py#L712-L722)). `from_dict` ignores the saved `w` and `h`.

### `CanvasImageItem(QGraphicsPixmapItem)` — [725–760](../pad.py#L725-L760)

An image on the canvas. `to_dict` ([733–745](../pad.py#L733-L745)) saves the image's file path. It
embeds the image as **base64** (binary data written as plain text characters) only when that file
no longer exists. `from_dict` ([747–760](../pad.py#L747-L760)) returns `None` if it cannot load the
image, and the image is then silently skipped.

### `CanvasStroke(QGraphicsPathItem)` — [763–786](../pad.py#L763-L786)

One freehand line. **Its constructor raises `TypeError` at line [769](../pad.py#L769)** with the
installed PyQt5, so drawing crashes the app
([stroke-setbrush-crash](known-issues.md#stroke-setbrush-crash)). Confirmed on 2026-10-28:

```
TypeError: setBrush(self, brush: Union[QBrush, Union[QColor, Qt.GlobalColor], QGradient]):
argument 1 has unexpected type 'BrushStyle'
```

### `CanvasView(QGraphicsView)` — [789–937](../pad.py#L789-L937)

The canvas surface: tools, zoom, undo and saving to a dictionary.

- `changed = pyqtSignal()` ([790](../pad.py#L790)). A **signal** is a message an object sends
  ("something changed"). Any function connected to it (a **slot**) is then called. Signals and
  slots are how Qt objects talk without knowing about each other.
- `__init__` ([792–817](../pad.py#L792-L817)): scene from −5000 to 5000, undo stack
  ([802](../pad.py#L802)), Ctrl+Z and Ctrl+Shift+Z shortcuts ([812–817](../pad.py#L812-L817)).
- Mouse handlers, by tool ([834–882](../pad.py#L834-L882)): `select`, `text`, `draw`, `erase`,
  `image`.
- `keyPressEvent` ([884–889](../pad.py#L884-L889)): Delete or Backspace removes **every selected
  item**, even while you type inside a selected card.
- `serialize` / `deserialize` ([923–937](../pad.py#L923-L937)). To **serialize** is to turn
  objects into data that can be written to a file (here, a dictionary that becomes JSON).

Read first: `mousePressEvent`, `mouseReleaseEvent`, `serialize`, `deserialize`.

### `CanvasTab(QWidget)` — [940–1081](../pad.py#L940-L1081)

Holds the canvas toolbar and the `CanvasView`, and autosaves.

- `_on_changed` ([1043–1050](../pad.py#L1043-L1050)): marks the tab modified, adds `• ` to the tab
  title, restarts the 2-second autosave timer.
- `_auto_save` ([1052–1066](../pad.py#L1052-L1066)): writes the JSON file and **ignores every
  error** (`except Exception: pass`).
- Typing inside a card does not emit `changed`, so it does not trigger autosave
  ([canvas-card-text-not-tracked](known-issues.md#canvas-card-text-not-tracked)).

### `CollabTab(QWidget)` — [1086–1151](../pad.py#L1086-L1151)

Shows the collab-poc web client. `_load_page` ([1137–1144](../pad.py#L1137-L1144)) loads the local
build `~/collab-poc/dist-web/index.html` if it exists, otherwise `http://localhost:3000`. It has no
`editor`, and its `modified` flag is always False.

### `NoteTab(QWidget)` — [1156–1176](../pad.py#L1156-L1176)

A container: a `LineNumberGutter` next to a `PadEditor`, with a `CodeHighlighter` attached to the
editor's document ([1167–1172](../pad.py#L1167-L1172)). It also stores `filepath` and `modified`.

### `Pad(QMainWindow)` — [1181–1837](../pad.py#L1181-L1837)

The main window. About 650 lines, so read it by section:

| Lines | Methods | What they do |
|-------|---------|--------------|
| [1182–1213](../pad.py#L1182-L1213) | `__init__` | Tabs, "+" button, status bar, menus, toolbar, starts the collab server, opens one empty note |
| [1215–1220](../pad.py#L1215-L1220) | `current_editor`, `current_tab` | `current_editor` returns `None` for canvas and collab tabs |
| [1224–1306](../pad.py#L1224-L1306) | `_build_menus`, `_action` | Every menu item and its shortcut |
| [1310–1418](../pad.py#L1310-L1418) | `_build_toolbar` and helpers, `toggle_toolbar`, `toggle_line_numbers` | The Format toolbar; inner helper `tb()` at [1351](../pad.py#L1351) |
| [1422–1535](../pad.py#L1422-L1535) | tab methods | New-tab dialog, `new_canvas_tab`, `new_tab`, collab server start/stop, `close_tab`, `on_tab_change`, `on_text_changed` |
| [1539–1614](../pad.py#L1539-L1614) | file methods | `new_window`, `open_file`, `_load_into`, `save_file`, `save_file_as`, `_write`, `print_doc` |
| [1618–1783](../pad.py#L1618-L1783) | format methods | Bold/italic/underline, colours, `_apply_format`, insert link/code/table/list/checkbox/image, `set_heading`, font |
| [1787–1802](../pad.py#L1787-L1802) | zoom | Has no effect today ([zoom-does-nothing](known-issues.md#zoom-does-nothing)) |
| [1806–1819](../pad.py#L1806-L1819) | `find_replace`, `update_format_state` | Opens the dialog; keeps the B/I/U buttons in sync with the cursor |
| [1823–1837](../pad.py#L1823-L1837) | `closeEvent` | Asks about unsaved tabs when the window closes |

Read first: `__init__`, `current_editor`, `_action`, `new_tab`, `save_file` → `_write`, `closeEvent`.

## Key data flows

A **data flow** is the path one user action takes through the code. Follow these with the file
open beside you.

### 1. Typing a character in a note

1. `PadEditor.keyPressEvent` ([340](../pad.py#L340)) decides: auto-pair, skip over a closer,
   delete an empty pair, or pass the key to `QTextEdit` (`super().keyPressEvent`, [374](../pad.py#L374)).
2. The document changes. Qt runs `CodeHighlighter.highlightBlock` on the changed line, and on the
   following lines while their block state keeps changing.
3. The document's `contentsChanged` signal fires once per keystroke. Three slots run (the order
   between them is not yet verified):
   - `_schedule_fmt` ([303](../pad.py#L303)) restarts the 120 ms timer.
   - `LineNumberGutter.update` ([512](../pad.py#L512)) asks for a repaint.
   - Through `textChanged`, the lambda at [1465](../pad.py#L1465) calls `on_text_changed`
     ([1530](../pad.py#L1530)): `modified = True`, and the tab title gets a `• `.
4. 120 ms after the last keystroke, `_apply_block_formats` ([307](../pad.py#L307)) walks **every
   line** and sets backgrounds. While it runs, `_fmt_applying` is True, so `_schedule_fmt` and
   `on_text_changed` ignore the changes it makes ([304](../pad.py#L304), [1531](../pad.py#L1531)).
5. Separately, `cursorPositionChanged` calls `update_format_state` ([1813](../pad.py#L1813)) to
   update the B/I/U buttons.

### 2. Opening a file

1. `open_file` ([1542](../pad.py#L1542)) shows a file dialog filtered to `*.html *.htm *.txt *.canvas`.
2. A `.canvas` path goes to `new_canvas_tab(path)` ([1446](../pad.py#L1446)): it adds an empty tab
   first, then `json.load`, then `canvas.deserialize`. On an error it shows a message box, and the
   empty tab stays open.
3. Any other path goes to `new_tab(path)` ([1463](../pad.py#L1463)), which also adds the tab first,
   then calls `_load_into` ([1552](../pad.py#L1552)). The file is read as UTF-8. `.html`/`.htm`
   goes through `setHtml`, everything else through `setPlainText`.
4. Every open creates a new tab, even if that file is already open.

### 3. Saving a file

1. `save_file` ([1567](../pad.py#L1567)): no `filepath` yet → `save_file_as`.
2. `save_file_as` ([1576](../pad.py#L1576)): the dialog offers `*.canvas` for a canvas, otherwise
   `Rich Text (*.html)` or `Plain Text (*.txt)`. There is no `.md` option.
3. `_write` ([1594](../pad.py#L1594)) opens the file with mode `"w"`, which **empties it
   immediately**, and only then builds the content:
   - canvas → `json.dump(serialize())`
   - path ending `.html`/`.htm` → `toHtml()`
   - **any other extension** → `toPlainText()` (all formatting and images are dropped)
4. On success: `modified = False`, the `• ` is removed, "Saved …" shows for 3 seconds.
5. On failure, `_write` shows an error box but returns nothing. `save_file` still returns `True`
   ([1573–1574](../pad.py#L1573-L1574)), so callers think the save worked.

The write is not **atomic**. An atomic save either fully replaces the old file or leaves it
untouched; a crash halfway through cannot leave a half-written file. See
[write-truncates-before-content](known-issues.md#write-truncates-before-content).

### 4. Canvas autosave

1. Adding, moving, drawing, erasing or deleting calls `self.changed.emit()`
   ([875](../pad.py#L875), [880](../pad.py#L880), [888](../pad.py#L888), [897](../pad.py#L897),
   [913](../pad.py#L913), [921](../pad.py#L921)).
2. `changed` is connected to `CanvasTab._on_changed` ([951](../pad.py#L951),
   [1043](../pad.py#L1043)): mark modified, add `• `, restart the 2-second single-shot timer.
3. When the timer fires, `_auto_save` ([1052](../pad.py#L1052)) returns early if the canvas has
   never been saved (no `filepath`). Otherwise it writes the JSON, clears `modified` and shows
   "Auto-saved HH:MM".
4. Not covered: typing inside a card, and canvas undo/redo. Neither emits `changed`.

### 5. Collab server lifecycle

1. `Pad.__init__` calls `_start_collab_server` ([1212](../pad.py#L1212), [1477](../pad.py#L1477)).
   It needs `npx` on PATH and `~/collab-poc/src/start.ts`. If either is missing it returns quietly.
2. It runs `npx tsx start.ts` with `subprocess.Popen` ([1484–1490](../pad.py#L1484-L1490)), with
   output thrown away (`DEVNULL`) and no console window. Any error is swallowed.
3. A Collab tab never talks to the process. It only loads a page ([1137](../pad.py#L1137)).
4. `closeEvent` stops the server **first** ([1824](../pad.py#L1824)), before asking about unsaved
   tabs. `_stop_collab_server` ([1494–1501](../pad.py#L1494-L1501)) calls `terminate()`, waits up
   to 3 seconds, then `kill()`.
5. On Windows, `npx` is a batch file, so `terminate()` only stops the outer `cmd.exe`. The real
   `node` server keeps running after the app closes. This was verified with the real collab-poc
   ([collab-server-orphan](known-issues.md#collab-server-orphan)).
6. Every `new_window()` creates another `Pad`, which starts another server.

## On-disk formats today

There is no vault and no fixed folder. Files go wherever the save dialog points.

### `.html` (rich-text notes)

Qt's own HTML 4 output from `toHtml()`. A shortened real sample:

```html
<!DOCTYPE HTML PUBLIC "-//W3C//DTD HTML 4.0//EN" "http://www.w3.org/TR/REC-html40/strict.dtd">
<html><head><meta name="qrichtext" content="1" /><style type="text/css">
p, li { white-space: pre-wrap; }
</style></head><body style=" font-family:'Consolas'; font-size:14px; font-weight:400; font-style:normal;">
<p style=" margin-top:0px; ... -qt-user-state:0; background-color:#0d0d0d;">hi☐ </p></body></html>
```

- Every paragraph carries a `background-color`, added by `_apply_block_formats`.
- Syntax-highlighting colours are **not** saved. The highlighter recomputes them on load.
- Images are inline `data:image/png;base64,…` URIs, at most 600 px wide.
- Checkboxes are the literal characters `☐` and `☑`.
- Headings are `<span style="font-size:22pt; font-weight:600;">`, not `<h1>` (see
  [How headings work today](#how-headings-work-today)).

### `.txt` (and any extension that is not `.html`/`.htm`)

`toPlainText()` in UTF-8. All formatting is lost. Each image becomes an invisible placeholder
character (U+FFFC).

### `.canvas`

One line of JSON written by `json.dump` with no indent. Its shape:

```json
{"type": "canvas",
 "items": [
   {"kind": "text",   "x": 0.0, "y": 0.0, "w": 220, "h": 160, "bg": "#1e2030", "html": "<full Qt HTML document>"},
   {"kind": "image",  "x": 0.0, "y": 0.0, "w": 600, "h": 400, "path": "C:/…/photo.png", "b64": "<only if path is missing>"},
   {"kind": "stroke", "color": "#e0e0e0", "width": 2, "pts": [[0.0, 0.0], [3.5, 1.0]]}
 ]}
```

- Items are written topmost-first and re-added in that order, so overlapping items swap stacking
  order on every save and load ([canvas-zorder-flips](known-issues.md#canvas-zorder-flips)).
- Stroke `pts` include Qt's hidden curve control points, so strokes reload with a different shape.
- This is **not** the Obsidian JSON Canvas format. The new app will use JSON Canvas 1.0 and needs a
  converter for these files ([ADR 0006](decisions/0006-json-canvas.md)).

## Keyboard shortcuts today

A **shortcut** here is a key combination attached to a `QAction` (a menu or toolbar command) or to
a `QShortcut` object. When two active shortcuts in the same window share a key, Qt calls the key
**ambiguous**, prints `QAction::event: Ambiguous shortcut overload`, and runs **neither**.

| Key | Action | Defined at | Works? |
|-----|--------|-----------|--------|
| Ctrl+T | New text-note tab (no prompt) | [1228](../pad.py#L1228) | Yes |
| Ctrl+N | New window | [1229](../pad.py#L1229) | Window disappears later ([new-window-garbage-collected](known-issues.md#new-window-garbage-collected)) |
| Ctrl+O | Open | [1231](../pad.py#L1231) | Yes |
| Ctrl+S | Save | [1233](../pad.py#L1233) | Yes, but can report success after a failure |
| Ctrl+Shift+S | Save As | [1234](../pad.py#L1234) | Yes |
| Ctrl+P | Print | [1236](../pad.py#L1236) | Crashes on a canvas/collab tab after the print dialog is accepted |
| Ctrl+Q | Exit | [1238](../pad.py#L1238) | Yes |
| Ctrl+Z | Edit > Undo (menu) | [1241](../pad.py#L1241) | In a note: handled by the editor. On a canvas: **ambiguous** with the canvas shortcut, nothing happens |
| Ctrl+Z | Canvas undo (`QShortcut`) | [812](../pad.py#L812) | **Ambiguous**, see above. The canvas Undo button works. |
| Ctrl+Shift+Z | Canvas redo (`QShortcut`) | [815](../pad.py#L815) | Yes |
| Ctrl+Y | Edit > Redo | [1242](../pad.py#L1242) | **Crashes** the app on a focused canvas |
| Ctrl+X / C / V / A | Cut / Copy / Paste / Select All | [1244–1247](../pad.py#L1244-L1247) | In a note: yes. Ctrl+C on a focused canvas **crashes** (verified); X, V, A use the same code (not tested separately) |
| Ctrl+H | Find & Replace | [1249](../pad.py#L1249) | Yes |
| Ctrl+K | Insert Link (menu **and** toolbar) | [1251](../pad.py#L1251), [1385](../pad.py#L1385) | **Ambiguous** while the toolbar is visible |
| Ctrl+Shift+K | Insert Code Block (menu **and** toolbar) | [1252](../pad.py#L1252), [1386](../pad.py#L1386) | **Ambiguous** while the toolbar is visible |
| Ctrl++ | Zoom In | [1262](../pad.py#L1262) | Runs, has no effect |
| Ctrl+- | Zoom Out | [1263](../pad.py#L1263) | Runs, has no effect |
| Ctrl+0 | Reset Zoom | [1264](../pad.py#L1264) | Runs, has no effect |
| Ctrl+L | Toggle line numbers (all note tabs) | [1266](../pad.py#L1266) | Yes |
| Ctrl+B | Bold (menu **and** toolbar) | [1270](../pad.py#L1270), [1362](../pad.py#L1362) | **Ambiguous** while the toolbar is visible |
| Ctrl+I | Italic (menu **and** toolbar) | [1271](../pad.py#L1271), [1363](../pad.py#L1363) | **Ambiguous** while the toolbar is visible |
| Ctrl+U | Underline (menu **and** toolbar) | [1272](../pad.py#L1272), [1364](../pad.py#L1364) | **Ambiguous** while the toolbar is visible |
| Ctrl+1 / 2 / 3 | Heading 1 / 2 / 3 | [1274–1276](../pad.py#L1274-L1276) | Runs; see [How headings work today](#how-headings-work-today) |
| Delete / Backspace | Remove selected canvas items | [884–889](../pad.py#L884-L889) | Yes, but also deletes a selected card while you type in it |

Notes on the conflicts:

- The toolbar is visible on note tabs by default. With View > Toggle Toolbar hidden, Ctrl+B, I, U,
  K and Shift+K all work, because Qt ignores shortcuts on hidden widgets (verified).
  `on_tab_change` ([1525–1528](../pad.py#L1525-L1528)) hides the toolbar on canvas and collab
  tabs.
- Ctrl+Z inside a canvas card's text box is handled by that text box, not by the canvas.
- Whether pressing Ctrl and the `=` key counts as "Ctrl++" is not yet verified. It does not matter
  today because zoom does nothing.
- The new app binds every key exactly once, from one registry. Its keys differ from these (for
  example Ctrl+N becomes "new note"). See [keybindings](keybindings.md).

## How headings work today

`set_heading` ([1771–1775](../pad.py#L1771-L1775)) is **character formatting only**. Qt
separates two kinds of format:

- a **character format** applies to individual characters (font size, bold, colour);
- a **block format** applies to a whole line or paragraph (alignment, margins, heading level).

Ctrl+1/2/3 builds a character format of 22, 17 or 13 points plus bold, and calls `_apply_format`
([1670–1678](../pad.py#L1670-L1678)). Verified behaviour:

| Situation | What happens |
|-----------|--------------|
| Text is selected | Only the selected characters become big and bold |
| Nothing is selected | **No existing text changes.** Only the characters you type next get the heading format |
| Pressing Ctrl+1 twice | Nothing toggles. There is no "back to normal text" action |
| What Qt records | `blockFormat().headingLevel()` stays 0. Saved HTML has a styled `<span>`, not `<h1>` |

The sizes 22/17/13 are typed twice: in the menu ([1274–1276](../pad.py#L1274-L1276)) and on the
toolbar ([1399–1401](../pad.py#L1399-L1401)). Because a heading is not recorded per line, nothing
can reliably find the headings in a note, so an outline panel cannot be built on top of this. The
new editor treats a heading as a line that starts with `#` ([ADR 0002](decisions/0002-plain-markdown-editor.md)).

## External dependencies

| Dependency | Required? | Notes |
|------------|-----------|-------|
| PyQt5 (QtWidgets, QtGui, QtCore, QtPrintSupport) | Yes | 5.15.11 installed, bundles Qt 5.15.2 |
| PyQtWebEngine | Optional | 5.15.7 installed. Without it the Collab tab shows install instructions. The new-tab dialog shows its Collab button only when PyQtWebEngine is installed **and** `~/collab-poc/dist-web/index.html` exists ([1423](../pad.py#L1423)) |
| Node.js `npx` + `C:\Users\iphon\collab-poc` | Optional | Used only for the collab server. collab-poc is a TypeScript project (Yjs + `ws`). `tsx` is not in its `package.json` or `node_modules`. On this machine `npx` runs a copy it downloaded earlier into its cache (`%LocalAppData%\npm-cache\_npx`). On a machine without that copy, npx would first try to download it (not tested) |
| `pad.spec` (PyInstaller) | Build only | Builds the exe from `C:\Users\iphon\.local\bin\pad.py`, **not the repo copy**. On 2026-10-28 the two files were identical, but nothing keeps them in sync. `console=False`, so a crash in the exe shows no traceback |
| CI (`.github/workflows/python-package.yml`) | — | GitHub's starter template. Runs on Ubuntu with Python 3.9, 3.10 and 3.11, while the app runs on 3.13. Installs only flake8 and pytest; there is no `requirements.txt`, so PyQt5 is not installed. There are no tests. Per pytest's documentation, "no tests collected" exits with code 5, which fails the step. The actual CI result on GitHub was not checked (not yet verified) |

`notepad.html` in the repo root is not used by `pad.py`.

## Known issues at a glance

The research found 38 confirmed issues. Full details, causes and fix hints are in
[known-issues.md](known-issues.md). **Status** says what to do about each one:

- **M0**: part of the warm-up milestone. Fix it in `pad.py` first.
- **pad.py fix**: worth fixing in `pad.py` while it is still the daily driver. Optional practice.
- **New app**: not worth fixing in `pad.py`. The new design removes the cause.

### High severity (crash, data loss, or a core feature unusable)

| Issue | Area | Status |
|-------|------|--------|
| [stroke-setbrush-crash](known-issues.md#stroke-setbrush-crash): drawing crashes the app | Canvas | M0 |
| [edit-actions-none-editor-crash](known-issues.md#edit-actions-none-editor-crash): Edit menu / Ctrl+C / Ctrl+Y crash on a canvas | App lifecycle | M0 |
| [replace-all-on-html](known-issues.md#replace-all-on-html): Replace All can erase the note | Editor | pad.py fix |
| [block-format-undo-loop](known-issues.md#block-format-undo-loop): Ctrl+Z gets stuck | Editor | New app |
| [block-format-quadratic](known-issues.md#block-format-quadratic): long notes freeze the app on open | Performance | New app |
| [save-returns-true-on-failure](known-issues.md#save-returns-true-on-failure): failed save still closes the tab | Files & saving | pad.py fix |
| [closeevent-order-and-ignored-save](known-issues.md#closeevent-order-and-ignored-save): cancelling Save As on exit still exits | Files & saving | pad.py fix |
| [canvas-card-text-not-tracked](known-issues.md#canvas-card-text-not-tracked): card text never autosaves | Canvas | pad.py fix |
| [backspace-deletes-card](known-issues.md#backspace-deletes-card): Backspace deletes the whole card | Canvas | pad.py fix |

### Medium severity

| Issue | Area | Status |
|-------|------|--------|
| [canvas-undo-shortcut-ambiguous](known-issues.md#canvas-undo-shortcut-ambiguous) | Canvas | M0 |
| [duplicate-format-shortcuts](known-issues.md#duplicate-format-shortcuts) | Editor | M0 |
| [canvas-undo-not-persisted](known-issues.md#canvas-undo-not-persisted) | Canvas | pad.py fix |
| [drag-unselected-not-recorded](known-issues.md#drag-unselected-not-recorded) | Canvas | pad.py fix |
| [closed-tabs-never-deleted](known-issues.md#closed-tabs-never-deleted) | App lifecycle | pad.py fix |
| [write-truncates-before-content](known-issues.md#write-truncates-before-content) | Files & saving | pad.py fix |
| [autosave-silent-except](known-issues.md#autosave-silent-except) | Files & saving | pad.py fix |
| [plaintext-save-drops-formatting](known-issues.md#plaintext-save-drops-formatting) | Files & saving | New app |
| [canvas-image-absolute-path](known-issues.md#canvas-image-absolute-path) | Canvas | New app |
| [zoom-does-nothing](known-issues.md#zoom-does-nothing) | Editor | pad.py fix |
| [heading-not-line-based](known-issues.md#heading-not-line-based) | Editor | New app |
| [gutter-paint-from-top](known-issues.md#gutter-paint-from-top) | Performance | pad.py fix |
| [new-window-garbage-collected](known-issues.md#new-window-garbage-collected) | App lifecycle | pad.py fix |
| [collab-server-orphan](known-issues.md#collab-server-orphan) | App lifecycle | pad.py fix |
| [single-file-untestable](known-issues.md#single-file-untestable) | Design | New app |
| [html-storage-vs-vault](known-issues.md#html-storage-vs-vault) | Design | New app |

### Low severity

| Issue | Area | Status |
|-------|------|--------|
| [tab-width-wrong](known-issues.md#tab-width-wrong) | Editor | M0 |
| [canvas-zorder-flips](known-issues.md#canvas-zorder-flips) | Canvas | pad.py fix |
| [stroke-serialization-shape](known-issues.md#stroke-serialization-shape) | Canvas | New app |
| [card-selection-border-always](known-issues.md#card-selection-border-always) | Canvas | pad.py fix |
| [autopair-quotes-in-prose](known-issues.md#autopair-quotes-in-prose) | Editor | pad.py fix |
| [link-format-bleeds](known-issues.md#link-format-bleeds) | Editor | pad.py fix |
| [replace-one-case-and-find-wrap](known-issues.md#replace-one-case-and-find-wrap) | Editor | pad.py fix |
| [checkbox-click-adjacent](known-issues.md#checkbox-click-adjacent) | Editor | New app |
| [highlighter-rule-order](known-issues.md#highlighter-rule-order) | Editor | pad.py fix |
| [open-non-utf8-leaves-tab](known-issues.md#open-non-utf8-leaves-tab) | Files & saving | pad.py fix |
| [base64-images-in-html](known-issues.md#base64-images-in-html) | Performance | New app |
| [canvas-autosave-full-serialize](known-issues.md#canvas-autosave-full-serialize) | Performance | New app |
| [magic-numbers-and-colours](known-issues.md#magic-numbers-and-colours) | Design | New app |

## How to read `pad.py`: a suggested order

Read in small sessions. After each step, try to say out loud what the code does.

1. **`main()` and `Pad.__init__`** ([1840–1850](../pad.py#L1840-L1850), [1182–1213](../pad.py#L1182-L1213)).
   How a Qt app starts, and what the window builds.
2. **`_action` and `_build_menus`** ([1224–1306](../pad.py#L1224-L1306)). How a menu item, its
   shortcut and its function are connected. Compare with `tb()` at [1351](../pad.py#L1351) and
   you will see why Ctrl+B is ambiguous.
3. **`new_tab` → `_load_into` → `save_file` → `_write`** ([1463](../pad.py#L1463),
   [1552](../pad.py#L1552), [1567](../pad.py#L1567), [1594](../pad.py#L1594)). File input and
   output, and how errors are (not) passed back.
4. **`PadEditor`** ([287–388](../pad.py#L287-L388)). Event handlers (`keyPressEvent`,
   `mousePressEvent`), timers and the debounce.
5. **`CodeHighlighter`** ([227–282](../pad.py#L227-L282)). Regexes and block state. The new
   editor's highlighter builds on the same idea.
6. **The undo commands, then `CanvasView`** ([624–649](../pad.py#L624-L649),
   [789–937](../pad.py#L789-L937)). Undo stacks, mouse events and serialization.
7. **`CanvasTab`** ([940–1081](../pad.py#L940-L1081)). Signals wired to an autosave timer.
8. **`closeEvent` and the collab server** ([1823–1837](../pad.py#L1823-L1837),
   [1477–1501](../pad.py#L1477-L1501)). Order of operations and subprocesses.

Skip the long constant tables (`SYNTAX_RULES`, `QSS`) on a first read. Come back to them when a
known issue points there.
