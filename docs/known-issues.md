# Known issues in `pad.py`

This is the list of 38 confirmed problems in the legacy app. Each one was found by reading the
code, then checked a second time by running it on this machine (Python 3.13.14, PyQt5 5.15.11,
Qt 5.15.2). Line numbers were re-checked against [`pad.py`](../pad.py) at commit `927ca42`.
Anything that could not be confirmed says **not yet verified**.

For a tour of how the code fits together, read [current state](02-current-state.md) first. Terms
are defined in the [glossary](glossary.md).

## How to read an entry

Each entry has a heading you can link to (for example `known-issues.md#stroke-setbrush-crash`) and
these fields:

| Field | Meaning |
|-------|---------|
| **Severity** | **high**: crash, data loss, or a core feature unusable. **medium**: a real bug with a workaround, or a narrower data-loss risk. **low**: annoying or cosmetic. |
| **Difficulty** | **starter**: a few lines, one idea. **intermediate**: several methods, or a concept that is new to you. **advanced**: a design change. |
| **Status** | **M0**: part of the warm-up milestone ([roadmap](05-roadmap.md)). **pad.py fix**: worth fixing while `pad.py` is the daily driver; optional practice. **New app**: won't fix in `pad.py`, because the new design removes the cause (link given). |
| **Where** | Links into `pad.py` |
| **What happens** | How to see the bug yourself |
| **Why** | The cause |
| **Fix direction** | A hint, not a solution. You write the fix. |
| **Concept** | The Python or Qt idea the fix practises |

One fact explains why several bugs "crash" the app: when Python code inside a Qt event handler or
slot raises an exception that nothing catches, the process ended on this machine with no error
message (exit code 127). This is deliberate: since PyQt 5.5, "an unhandled Python exception will
result in a call to Qt's `qFatal()` function. By default this will call `abort()` and the
application will terminate"
([PyQt5 docs](https://www.riverbankcomputing.com/static/Docs/PyQt5/incompatibilities.html)).

## Index

| Issue | Area | Severity | Difficulty | Status |
|-------|------|----------|------------|--------|
| [stroke-setbrush-crash](#stroke-setbrush-crash) | Canvas | high | starter | M0 |
| [edit-actions-none-editor-crash](#edit-actions-none-editor-crash) | App lifecycle | high | starter | M0 |
| [duplicate-format-shortcuts](#duplicate-format-shortcuts) | Editor | medium | starter | M0 |
| [canvas-undo-shortcut-ambiguous](#canvas-undo-shortcut-ambiguous) | Canvas | medium | intermediate | M0 |
| [tab-width-wrong](#tab-width-wrong) | Editor | low | intermediate | M0 |
| [replace-all-on-html](#replace-all-on-html) | Editor | high | intermediate | pad.py fix |
| [block-format-undo-loop](#block-format-undo-loop) | Editor | high | advanced | New app |
| [heading-not-line-based](#heading-not-line-based) | Editor | medium | advanced | New app |
| [zoom-does-nothing](#zoom-does-nothing) | Editor | medium | intermediate | pad.py fix |
| [autopair-quotes-in-prose](#autopair-quotes-in-prose) | Editor | low | starter | pad.py fix |
| [link-format-bleeds](#link-format-bleeds) | Editor | low | starter | pad.py fix |
| [replace-one-case-and-find-wrap](#replace-one-case-and-find-wrap) | Editor | low | starter | pad.py fix |
| [checkbox-click-adjacent](#checkbox-click-adjacent) | Editor | low | intermediate | New app |
| [highlighter-rule-order](#highlighter-rule-order) | Editor | low | intermediate | pad.py fix |
| [canvas-card-text-not-tracked](#canvas-card-text-not-tracked) | Canvas | high | intermediate | pad.py fix |
| [backspace-deletes-card](#backspace-deletes-card) | Canvas | high | intermediate | pad.py fix |
| [canvas-undo-not-persisted](#canvas-undo-not-persisted) | Canvas | medium | intermediate | pad.py fix |
| [drag-unselected-not-recorded](#drag-unselected-not-recorded) | Canvas | medium | intermediate | pad.py fix |
| [canvas-image-absolute-path](#canvas-image-absolute-path) | Canvas | medium | intermediate | New app |
| [canvas-zorder-flips](#canvas-zorder-flips) | Canvas | low | starter | pad.py fix |
| [stroke-serialization-shape](#stroke-serialization-shape) | Canvas | low | intermediate | New app |
| [card-selection-border-always](#card-selection-border-always) | Canvas | low | starter | pad.py fix |
| [save-returns-true-on-failure](#save-returns-true-on-failure) | Files & saving | high | intermediate | pad.py fix |
| [closeevent-order-and-ignored-save](#closeevent-order-and-ignored-save) | Files & saving | high | intermediate | pad.py fix |
| [write-truncates-before-content](#write-truncates-before-content) | Files & saving | medium | intermediate | pad.py fix |
| [autosave-silent-except](#autosave-silent-except) | Files & saving | medium | starter | pad.py fix |
| [plaintext-save-drops-formatting](#plaintext-save-drops-formatting) | Files & saving | medium | advanced | New app |
| [open-non-utf8-leaves-tab](#open-non-utf8-leaves-tab) | Files & saving | low | starter | pad.py fix |
| [closed-tabs-never-deleted](#closed-tabs-never-deleted) | App lifecycle | medium | intermediate | pad.py fix |
| [new-window-garbage-collected](#new-window-garbage-collected) | App lifecycle | medium | intermediate | pad.py fix |
| [collab-server-orphan](#collab-server-orphan) | App lifecycle | medium | advanced | pad.py fix |
| [block-format-quadratic](#block-format-quadratic) | Performance | high | advanced | New app |
| [gutter-paint-from-top](#gutter-paint-from-top) | Performance | medium | intermediate | pad.py fix |
| [base64-images-in-html](#base64-images-in-html) | Performance | low | intermediate | New app |
| [canvas-autosave-full-serialize](#canvas-autosave-full-serialize) | Performance | low | intermediate | New app |
| [single-file-untestable](#single-file-untestable) | Design | medium | advanced | New app |
| [html-storage-vs-vault](#html-storage-vs-vault) | Design | medium | advanced | New app |
| [magic-numbers-and-colours](#magic-numbers-and-colours) | Design | low | starter | New app |

**Suggested order if you fix things in `pad.py`:** the five M0 issues first, then the high-severity
data-loss issues (`save-returns-true-on-failure`, `closeevent-order-and-ignored-save`,
`canvas-card-text-not-tracked`, `backspace-deletes-card`, `replace-all-on-html`), because
`pad.py` holds your real notes until the new app reaches parity.

---

## Editor

### duplicate-format-shortcuts

**Ctrl+B, I, U, K and Shift+K do nothing while the toolbar is visible** · Severity: medium ·
Difficulty: starter · Status: **M0**

- **Where:** menu actions [pad.py:1251-1252](../pad.py#L1251-L1252),
  [pad.py:1270-1272](../pad.py#L1270-L1272); toolbar actions
  [pad.py:1362-1364](../pad.py#L1362-L1364), [pad.py:1385-1386](../pad.py#L1385-L1386).
- **What happens:** select a word in a note, press Ctrl+B. Nothing happens, and Qt prints
  `QAction::event: Ambiguous shortcut overload: Ctrl+B`. The toolbar **B** button still works.
  After View > Toggle Toolbar hides the toolbar, all five shortcuts work (verified).
- **Why:** each command is created twice, once by `_action` for the menu and once by `tb()` for the
  toolbar. Both `QAction` objects belong to the main window and have the same key. Two visible
  actions with one key make the key ambiguous, so Qt runs neither.
- **Fix direction:** create each action once, keep a reference to it, and add that same object to
  both the menu and the toolbar. One `QAction` can appear in many places. Decide how the toolbar
  keeps its short label ("B") while the menu shows "Bold": look at `setIconText`.
- **Concept:** reusing one object instead of duplicating it; DRY ("don't repeat yourself").

### tab-width-wrong

**Tab is less than half the width of four spaces** · Severity: low · Difficulty: intermediate ·
Status: **M0**

- **Where:** [pad.py:299-301](../pad.py#L299-L301).
- **What happens:** at the start of a line, press Tab. On the next line type four spaces. On Windows
  the Tab is about 15 px wide; four Consolas spaces are about 32 px (measured on the native Windows
  platform). Compare at the start of a line, because tab stops are fixed positions, not fixed widths.
- **Why:** two bugs. The comment says 4 spaces but the code multiplies by 5. More importantly, the
  width is measured in `__init__`, before the stylesheet sets Consolas 14 px, so it measures a
  space in the default dialog font (about 3 px wide). Changing 5 to 4 alone makes the tab
  narrower, not right.
- **Fix direction:** measure the space after the real font is in place, and again whenever the font
  changes. Qt tells a widget about font changes through `changeEvent` with event type
  `QEvent.FontChange`. Also move the local import on line 300 to the top of the file.
- **Concept:** object initialisation order; comments drifting away from code.

### replace-all-on-html

**Replace All can erase or corrupt the whole note, and Undo cannot bring it back** · Severity: high
· Difficulty: intermediate · Status: **pad.py fix**

- **Where:** `FindReplaceDialog.replace_all`, [pad.py:603-612](../pad.py#L603-L612).
- **What happens:** type `abc`, press Ctrl+H, Find `b`, Replace `X`, click Replace All. The note
  becomes empty, the status bar says "Replaced 5 occurrence(s)", and Ctrl+Z does nothing. Searching
  for `<` makes raw HTML appear as text in the note. Searching `a < b` finds nothing. Words that never
  appear in HTML markup (for example `hello`) are replaced correctly, which is why this can go
  unnoticed.
- **Why:** it runs `str.replace` on the `toHtml()` string, which also contains tag names, CSS and the
  DOCTYPE, then loads the result with `setHtml`. `setHtml` also clears the undo history. The
  "Match case" box is ignored.
- **Fix direction:** never edit the saved form of the data. Search the document itself in a loop
  (`QTextDocument.find` honours a case flag), replace through a `QTextCursor`, count as you go, and
  wrap the loop in `beginEditBlock()`/`endEditBlock()` so one Ctrl+Z undoes everything.
- **Concept:** data versus its serialized form; `while` loops over search results.
- **Until fixed:** use Replace (one at a time), not Replace All.

### block-format-undo-loop

**Ctrl+Z gets stuck and never undoes your typing** · Severity: high · Difficulty: advanced ·
Status: **New app**

- **Where:** `_schedule_fmt` and `_apply_block_formats`, [pad.py:303-338](../pad.py#L303-L338).
- **What happens:** in any note, type `hello`, Enter, `world`. Wait half a second. Press Ctrl+Z
  repeatedly, more than 120 ms apart. The text never changes, the redo history is cleared, and the
  tab is marked modified. Presses faster than 120 ms apart get past it. Right after opening a
  50-line file, the undo stack already holds 50 invisible steps.
- **Why:** `_apply_block_formats` sets a background on lines with `setBlockFormat`, and each call is
  an undo step. An unset background reads as black (`#000000`), never equal to `DARK` (`#0d0d0d`),
  so every ordinary line gets "fixed". Undoing that step changes the document, which restarts the
  120 ms timer, which re-applies the format as a new undo step. A feedback loop.
- **Fix direction (if you try it in `pad.py`):** visual-only styling should not be a document edit.
  Draw backgrounds through the highlighter or in painting code, or at least compare against "no
  background set" correctly so normal lines are left alone.
- **Concept:** feedback loops between signals; separating view state from document data.
- **Solved by:** the new editor keeps Markdown text in a `QPlainTextEdit` and only colours it with a
  highlighter, which never adds undo steps ([ADR 0002](decisions/0002-plain-markdown-editor.md); milestone M4 in
  the [roadmap](05-roadmap.md)).
- **Until then:** press Ctrl+Z in quick succession, or keep a saved copy before big edits.

### heading-not-line-based

**Ctrl+1/2/3 do not turn the current line into a heading** · Severity: medium · Difficulty:
advanced · Status: **New app**

- **Where:** `set_heading` [pad.py:1771-1775](../pad.py#L1771-L1775); menu
  [pad.py:1274-1276](../pad.py#L1274-L1276); toolbar [pad.py:1399-1401](../pad.py#L1399-L1401).
- **What happens:** put the cursor in a line and press Ctrl+1. Nothing visible changes until you type
  more. With a selection, only the selected characters get big and bold. There is no "back to normal
  text" action, and pressing the same key again does not toggle.
- **Why:** it merges a **character** format (point size + bold), not a **block** (line) format.
  Without a selection, `mergeCurrentCharFormat` only affects text typed next. The block's
  `headingLevel()` stays 0, so nothing can find headings later. Sizes 22/17/13 are typed in two
  places.
- **Fix direction:** a heading must be a property of the whole line. In Markdown that is simply a line
  starting with `#`.
- **Concept:** data modelling (what *is* a heading?); block versus inline formatting.
- **Solved by:** source-mode Markdown editing ([ADR 0002](decisions/0002-plain-markdown-editor.md)) and the heading
  keys Ctrl+0…Ctrl+6 in [keybindings](keybindings.md); milestones M5 and M6 in the
  [roadmap](05-roadmap.md).

### zoom-does-nothing

**View > Zoom In, Zoom Out and Reset Zoom have no effect** · Severity: medium · Difficulty:
intermediate · Status: **pad.py fix**

- **Where:** [pad.py:1787-1802](../pad.py#L1787-L1802); stylesheet [pad.py:182](../pad.py#L182).
- **What happens:** View > Zoom In several times (or Ctrl++). The text stays 14 px.
- **Why:** the stylesheet sets `font-size: 14px`. For a pixel-sized font, `pointSizeF()` returns −1,
  so `zoomIn(1)` computes size 0, which Qt rejects. And a stylesheet font always wins over
  `setFont()`, so Reset Zoom is overridden too. Switching the stylesheet to `pt` would **not** fix it,
  for the same reason (verified). Reset also uses 14 pt, a different size from 14 px (about 18.7 px
  at 96 DPI).
- **Fix direction:** choose one place that controls the editor font size: either code or the
  stylesheet, not both. Keep the base size in one named constant that Reset returns to. Note that
  headings set their own point sizes, so they would not scale with the widget font.
- **Concept:** reading library docs for edge cases; one source of truth.

### autopair-quotes-in-prose

**Typing `don't` gives `don't'`** · Severity: low · Difficulty: starter · Status: **pad.py fix**

- **Where:** `PAIRS` [pad.py:288-289](../pad.py#L288-L289); `keyPressEvent` skip-over
  [pad.py:345-351](../pad.py#L345-L351) and pair insertion [pad.py:354-359](../pad.py#L354-L359).
- **What happens:** type `don't` at the end of a line. A stray `'` is left after the `t`. With two
  apostrophes in one line (`it's John's`) the second one swallows the stray, so the bug shows up
  inconsistently.
- **Why:** every `'` and `"` inserts a closing partner, even in the middle of a word. The skip-over
  branch jumps over any matching closer, not just ones the editor inserted.
- **Fix direction:** only pair a quote when the character before the cursor is whitespace or the
  start of the line. Optionally remember which closers the editor inserted itself.
- **Concept:** string inspection and conditions; keeping small state between events.

### link-format-bleeds

**After Insert Link, everything you type next is part of the link** · Severity: low · Difficulty:
starter · Status: **pad.py fix**

- **Where:** `insert_link`, [pad.py:1680-1693](../pad.py#L1680-L1693) (the insert is line 1693).
- **What happens:** click the ⌁ toolbar button (Ctrl+K is ambiguous, see
  [duplicate-format-shortcuts](#duplicate-format-shortcuts)), enter a URL, keep typing. The new
  text is blue, underlined, and inside the same link.
- **Why:** when nothing resets it, the editor takes the format for new typing from the character just
  before the cursor, which is the link. The local `cursor` in `insert_link` is a copy, so changing
  only that copy does not help.
- **Fix direction:** after inserting, reset the editor's *current* character format to a plain one.
  A blank format falls back to the default colour, so set the `TEXT` colour if you want it.
- **Concept:** state that persists after a call; copies versus the real object.

### replace-one-case-and-find-wrap

**Replace never replaces a match that differs in case; a failed Find throws the cursor to the top**
· Severity: low · Difficulty: starter · Status: **pad.py fix**

- **Where:** `find_next` [pad.py:584-595](../pad.py#L584-L595); `replace_one`
  [pad.py:597-601](../pad.py#L597-L601).
- **What happens:** text `Hello world`, Find `hello`, Replace `Bye`, "Match case" off. Press Replace
  repeatedly: `Hello` is selected each time but never replaced. Separately, search for text that does
  not exist: the cursor jumps to the start of the note and your selection is lost.
- **Why:** the search ignores case, but `replace_one` compares `selectedText() == find` exactly. When
  `find` fails, `find_next` moves to the start, searches again, fails again, and stays there.
- **Fix direction:** compare using the same case rule the search used (`casefold()` on both sides).
  Remember the cursor before wrapping, and put it back if the wrapped search also fails.
- **Concept:** case-insensitive string comparison; saving and restoring state.

### checkbox-click-adjacent

**Clicking near a ☐ toggles it, and the click doesn't place the cursor** · Severity: low ·
Difficulty: intermediate · Status: **New app**

- **Where:** `PadEditor.mousePressEvent`, [pad.py:376-388](../pad.py#L376-L388).
- **What happens:** with `☐ buy milk`, click the left half of the space after the box: it becomes
  `☑`. Clicking empty space to the right of `todo ☐` also toggles it. When a toggle happens the
  cursor does not move.
- **Why:** `cursorForPosition` snaps to the nearest gap between characters, and the code checks the
  characters on both sides of that gap. On a toggle it returns without calling `super()`.
- **Fix direction:** hit-test the box's actual horizontal extent (caret position before and after
  it) and the line's vertical range. Keep the "character before" check, because it is what makes
  clicks on the right half of the box work.
- **Concept:** geometry and hit-testing; when to call the base-class method.
- **Solved by:** tasks become Markdown text `- [ ]` / `- [x]`, toggled with Ctrl+Enter (see
  [keybindings](keybindings.md)); milestone M5 in the [roadmap](05-roadmap.md).

### highlighter-rule-order

**Code colours are wrong when rules overlap; rust and go are never coloured** · Severity: low ·
Difficulty: intermediate · Status: **pad.py fix**

- **Where:** `LANGUAGES` [pad.py:76-77](../pad.py#L76-L77); rules
  [pad.py:81-161](../pad.py#L81-L161); apply loop [pad.py:276-280](../pad.py#L276-L280).
- **What happens:** in a ```` ```python ```` block, type `x = "#"; y = print`. The text `; y = ` is
  green like a comment.
- **Why:** every rule runs over the whole line, and later rules overwrite earlier ones. The comment
  rule colours from `#` to the end of the line; the string rule then recolours only `"#"`. Numbers
  inside strings get recoloured the same way. Patterns like `"""…"""` cannot span lines, because
  Qt passes one line at a time. `rust` and `go` have no rules. Also, `setFormat` *replaces* the
  format on a range, so token ranges lose the code background set at
  [pad.py:270-274](../pad.py#L270-L274) (not visible today because the block background covers it).
- **Fix direction:** scan each line once with one combined regex using named groups, so the first
  token that matches wins. Compile it once at import time and build each format once. Speed is not
  the main reason: Python already caches compiled patterns, and pre-compiling measured only about
  10–20% faster.
- **Concept:** regular expressions (alternation, named groups, `re.compile`); tokenizing.

---

## Canvas

### stroke-setbrush-crash

**Drawing on a canvas crashes the whole app** · Severity: high · Difficulty: starter · Status:
**M0**

- **Where:** constructor [pad.py:763-769](../pad.py#L763-L769) (the bad call is line 769). Call
  sites: mouse press [pad.py:844](../pad.py#L844), mouse release [pad.py:870](../pad.py#L870),
  load [pad.py:779-786](../pad.py#L779-L786).
- **What happens:** New tab > Canvas, click **Draw**, press the mouse on the canvas. The app closes
  without a save prompt, and unsaved work in every tab is lost. Opening a `.canvas` file that
  contains a stroke shows an error box and leaves a half-loaded tab (items before the first stroke
  appear; the tab has no file path).
- **Why:** `self.setBrush(Qt.NoBrush)` passes a brush *style*. In this PyQt5 version `setBrush`
  only accepts a `QBrush`, a `QColor` or a `QGradient`:
  `TypeError: setBrush(self, brush: Union[QBrush, Union[QColor, Qt.GlobalColor], QGradient]): argument 1 has unexpected type 'BrushStyle'`.
- **Fix direction:** read the error: it lists the types the method accepts. Give it one of those,
  built from the same style. `QBrush` is already imported (used at line 690). Then write a tiny
  pytest test that just constructs a `CanvasStroke`, so this can never come back unnoticed. (It
  needs PyQt5 installed. Locally that is fine; CI does not install PyQt5 until milestone M1 fixes it.)
- **Concept:** reading tracebacks and type errors; a first smoke test with pytest.

### canvas-undo-shortcut-ambiguous

**Ctrl+Z does nothing on the canvas** · Severity: medium · Difficulty: intermediate · Status:
**M0**

- **Where:** canvas shortcuts [pad.py:812-817](../pad.py#L812-L817); window Undo
  [pad.py:1241](../pad.py#L1241).
- **What happens:** add a card, click empty canvas, press Ctrl+Z. Nothing happens and Qt prints
  `Ambiguous shortcut overload: Ctrl+Z`. Ctrl+Shift+Z and the **↩ Undo** button work.
- **Why:** two shortcuts own Ctrl+Z while the canvas has focus: the window's Edit > Undo action and
  the canvas's own `QShortcut`. Qt treats that as ambiguous and runs neither.
- **Fix direction:** give each key exactly one owner. For example, the window's Undo and Redo ask the
  *current tab* to undo, and each tab type knows its own undo stack. This pairs naturally with
  [edit-actions-none-editor-crash](#edit-actions-none-editor-crash).
- **Concept:** polymorphism / duck typing (every tab has an `undo()`); one responsibility, one owner.

### canvas-card-text-not-tracked

**Text typed into a canvas card is never autosaved and gives no prompt on close** · Severity: high
· Difficulty: intermediate · Status: **pad.py fix**

- **Where:** card editor created at [pad.py:666](../pad.py#L666), loaded in
  [pad.py:719-722](../pad.py#L719-L722); `changed` connected at [pad.py:951](../pad.py#L951);
  `_on_changed` [pad.py:1043-1050](../pad.py#L1043-L1050); close prompts check `modified` at
  [pad.py:1511](../pad.py#L1511) and [pad.py:1827](../pad.py#L1827).
- **What happens:** open a saved `.canvas`, type letters into a card (no Backspace or Delete), close
  the tab. No prompt. Reopen: the text is gone. A manual Ctrl+S *does* save it.
- **Why:** the canvas only learns about changes through `CanvasView.changed`, which add, move, draw
  and delete emit. Nothing connects the card's `QTextEdit` text-changed signal to it. (Backspace and
  Delete do mark it modified, but only as a side effect of
  [backspace-deletes-card](#backspace-deletes-card).)
- **Fix direction:** when a card is created *or loaded*, connect its editor's text-changed signal so
  the view emits `changed`. Decide whether that wiring belongs in the card or in the view. Connect
  after the loaded text is set, or loading itself will mark the canvas modified.
- **Concept:** signals and slots (the observer pattern); wiring objects together.

### backspace-deletes-card

**Backspace while typing in a selected card deletes the whole card** · Severity: high · Difficulty:
intermediate · Status: **pad.py fix**

- **Where:** `CanvasView.keyPressEvent`, [pad.py:884-889](../pad.py#L884-L889).
- **What happens:** add a card, click its header (now selected), click into its text, type, press
  Backspace. The card disappears. The **↩ Undo** button brings it back with its text. If the canvas
  is saved or closed first, it is gone. Clicking straight into the text without selecting the header
  first does not trigger it.
- **Why:** the view receives the key first. It removes every selected item on Delete or Backspace,
  then passes the key on. It also emits `changed` even when nothing was selected.
- **Fix direction:** before treating the key as "delete items", check whether keyboard focus is inside
  an embedded widget (the scene's focus item is a `QGraphicsProxyWidget`). If so, just pass the key
  on. Only emit `changed` when something was actually removed.
- **Concept:** event propagation order; branching on application state.

### canvas-undo-not-persisted

**Canvas undo/redo is never saved** · Severity: medium · Difficulty: intermediate · Status:
**pad.py fix**

- **Where:** undo stack [pad.py:802](../pad.py#L802); undo shortcuts
  [pad.py:812-817](../pad.py#L812-L817); Undo/Redo buttons [pad.py:1004-1017](../pad.py#L1004-L1017);
  `_on_changed` [pad.py:1043-1050](../pad.py#L1043-L1050).
- **What happens:** on a saved canvas, delete a card, wait 3 seconds (autosave writes the file
  without it), click **↩ Undo**, close the tab. No prompt; reopen and the card is gone. It survives
  only if some other change triggers autosave first.
- **Why:** only mouse and key handlers emit `changed`. Nothing listens to the undo stack, so undo and
  redo change the scene without setting `modified` or starting autosave.
- **Fix direction:** make the undo stack the single source of truth for "something changed": it has a
  signal that fires on push, undo and redo. Check that loading a file (which clears the stack) does
  not leave the tab marked modified.
- **Concept:** single source of truth; signals.

### drag-unselected-not-recorded

**Dragging a card that wasn't selected is not recorded** · Severity: medium · Difficulty:
intermediate · Status: **pad.py fix**

- **Where:** snapshot [pad.py:848-849](../pad.py#L848-L849); release
  [pad.py:876-881](../pad.py#L876-L881).
- **What happens:** on a saved canvas, drag an unselected card by its header in one motion, close the
  tab. No prompt, no undo entry, and the file keeps the old position. (A manual save, or any later
  recorded change, does write the new position.) Images behave the same way (inferred from the code,
  not tested separately).
- **Why:** `mousePressEvent` records the positions of *selected* items before calling
  `super().mousePressEvent()`. The click that selects the card happens inside `super()`, so the card
  is not in the snapshot.
- **Fix direction:** take the "before" snapshot after the base class has handled the press, still only
  for the select tool. Or track moves per item with `itemChange`.
- **Concept:** order of operations around `super()` calls; dictionaries as snapshots.

### canvas-image-absolute-path

**Moving an image file makes it vanish from the canvas, and the next save deletes it for good** ·
Severity: medium · Difficulty: intermediate · Status: **New app**

- **Where:** insert [pad.py:899-913](../pad.py#L899-L913); `to_dict`/`from_dict`
  [pad.py:733-760](../pad.py#L733-L760); load [pad.py:927-936](../pad.py#L927-L936).
- **What happens:** insert an image on a canvas, save, move or delete the original image file, reopen
  the canvas. The image is silently missing. Make any edit (autosave) or save, and its entry is
  removed from the `.canvas` file.
- **Why:** images are stored by absolute path (for example `C:/Users/.../photo.png`). Bytes are
  embedded only when the file is already missing at save time. `from_dict` returns `None` when the
  path is gone, and `deserialize` skips it without a warning. Absolute paths also break on another PC.
- **Fix direction:** copy inserted images into the vault and store a vault-relative path; warn when an
  item cannot be loaded.
- **Concept:** relative versus absolute paths (`pathlib`); portable file formats.
- **Solved by:** JSON Canvas file nodes with vault-relative paths in `attachments/` ([ADR 0006](decisions/0006-json-canvas.md)); milestone M11.

### canvas-zorder-flips

**Overlapping canvas items swap stacking order on every save and load** · Severity: low ·
Difficulty: starter · Status: **pad.py fix**

- **Where:** `serialize` [pad.py:923-925](../pad.py#L923-L925) (line 924); `deserialize`
  [pad.py:927-937](../pad.py#L927-L937).
- **What happens:** add a red card, add a green card overlapping it (green on top), save, reopen. Red
  is now on top. Each further save and load flips them again.
- **Why:** `scene.items()` returns items topmost first. They are saved in that order and re-added in
  that order, and an item added later is drawn on top. So the stack reverses.
- **Fix direction:** save bottom-to-top (`items()` accepts a sort order), or save each item's z-value
  and restore it.
- **Concept:** list order; round-trip tests (save then load should equal the original).

### stroke-serialization-shape

**Saved strokes reload with a different, jagged shape** · Severity: low · Difficulty: intermediate
· Status: **New app**

- **Where:** `to_dict`/`from_dict` [pad.py:771-786](../pad.py#L771-L786); drawing
  [pad.py:852-859](../pad.py#L852-L859).
- **What happens:** only visible once [stroke-setbrush-crash](#stroke-setbrush-crash) is fixed. Draw a
  wavy stroke, save, reopen: it becomes a polyline that passes through points the original curve only
  bent towards.
- **Why:** drawing uses `quadTo`, which Qt stores as curve elements including invisible control
  points. `to_dict` saves every element as a plain point, and `from_dict` joins them with `lineTo`.
  Also, the last segment from the final midpoint to the last mouse position is never drawn (visual
  impact not yet verified).
- **Fix direction:** save the original mouse sample points (the real input) and rebuild the same
  smoothing on load, instead of saving Qt's internal path.
- **Concept:** storing source data versus derived data; round-trip tests.
- **Solved by:** strokes move to a `<name>.strokes.json` sidecar in the new canvas format ([ADR 0006](decisions/0006-json-canvas.md)); milestone M11.

### card-selection-border-always

**Every canvas card always shows the green "selected" border** · Severity: low · Difficulty: starter
· Status: **pad.py fix**

- **Where:** `CanvasTextBox.paint`, [pad.py:706-710](../pad.py#L706-L710).
- **What happens:** add two cards and click empty canvas. Both still have a green outline, so you can
  never tell which card is selected.
- **Why:** `int(option.state) & 1` tests bit value 1, which is `QStyle.State_Enabled`, not
  `State_Selected` (value 32768). Every enabled item passes the test.
- **Fix direction:** ask the item whether it is selected (`QGraphicsItem` has a method for that) or
  use the named flag. `QStyle` is not imported in `pad.py` today, so the method is simpler.
- **Concept:** bit flags and bitwise AND; named constants instead of magic numbers.

---

## Files & saving

### save-returns-true-on-failure

**A failed save still reports success, so closing the tab throws the edits away** · Severity: high ·
Difficulty: intermediate · Status: **pad.py fix**

- **Where:** `save_file` [pad.py:1567-1574](../pad.py#L1567-L1574); `save_file_as`
  [pad.py:1576-1592](../pad.py#L1576-L1592); `_write` [pad.py:1594-1608](../pad.py#L1594-L1608);
  `close_tab` [pad.py:1509-1520](../pad.py#L1509-L1520).
- **What happens:** open a file, then make its folder disappear (for example a OneDrive sync
  conflict). Edit, close the tab, choose Save. An error box appears, then the tab closes and the edits
  are lost. After a failed Save As, the tab even loses its `• ` marker while still unsaved.
- **Why:** `_write` catches every exception, shows a box and returns nothing. `save_file` and
  `save_file_as` return `True` anyway, and `save_file_as` stores the bad path. `close_tab` trusts
  that `True`.
- **Fix direction:** make `_write` tell its caller whether it worked (return a bool, or let the
  exception reach one place that handles it). Only update `filepath`, `modified` and the tab title,
  and only close, after a confirmed success. The exit path has the same problem: see
  [closeevent-order-and-ignored-save](#closeevent-order-and-ignored-save).
- **Concept:** return values as contracts; where to catch exceptions and where to let them travel.

### closeevent-order-and-ignored-save

**Cancelling Save As while quitting still quits; the collab server is stopped before you can cancel**
· Severity: high · Difficulty: intermediate · Status: **pad.py fix**

- **Where:** `closeEvent` [pad.py:1823-1837](../pad.py#L1823-L1837); `_stop_collab_server`
  [pad.py:1494-1501](../pad.py#L1494-L1501).
- **What happens:** new tab, type text, close the window, choose Save, press Cancel in the file
  dialog. The app exits without saving. Separately: close the window, then press Cancel. The window
  stays, but the collab server is already dead and is never restarted (it only starts in
  `__init__`, [pad.py:1212](../pad.py#L1212)).
- **Why:** `closeEvent` ignores what `save_file()` returns (line 1833) and accepts the close. And it
  stops the server on its first line, before it knows whether the window is really closing.
- **Fix direction:** decide first, act second. Copy the pattern `close_tab` already uses at
  [pad.py:1517-1518](../pad.py#L1517-L1518): if a save does not succeed, ignore the close event.
  Stop the server only just before accepting.
- **Concept:** order of operations; early return; using return values.

### write-truncates-before-content

**Saves are not atomic: the file is emptied before the new content exists** · Severity: medium ·
Difficulty: intermediate · Status: **pad.py fix**

- **Where:** `_write` [pad.py:1594-1602](../pad.py#L1594-L1602); `_auto_save`
  [pad.py:1052-1057](../pad.py#L1052-L1057); `CollabTab` [pad.py:1086-1151](../pad.py#L1086-L1151).
- **What happens:** open a Collab tab, press Ctrl+S, pick any file. The error
  `'CollabTab' object has no attribute 'editor'` appears, and the file you picked is now 0 bytes. If
  you picked an existing note, it is wiped. The bad path is remembered, so every later Ctrl+S empties
  it again.
- **Why:** `open(path, "w")` empties the file immediately; the content is built afterwards. If
  building fails, or the app or PC dies mid-write, the old file is already gone.
- **Fix direction:** build the full content as a string first. Write it to a temporary file in the same
  folder, flush and `os.fsync` it, then swap it into place with `os.replace`. Python documents
  `os.replace` as atomic on POSIX; on Windows the docs make no such promise, so treat it as best
  effort (and retry briefly if another program holds the file open). Also decide which tab types can be saved at all.
- **Concept:** safe file I/O; separating "compute" from "write".

### autosave-silent-except

**Canvas autosave hides every error** · Severity: medium · Difficulty: starter · Status:
**pad.py fix**

- **Where:** `_auto_save`, [pad.py:1052-1066](../pad.py#L1052-L1066).
- **What happens:** open a saved `.canvas`, make the file read-only, edit the canvas, wait 3 seconds.
  Nothing is saved and no error is shown. (The `• ` stays and the close prompt still appears, so there
  are clues, but never a reason.) Worse: if `serialize()` raises, the file has already been emptied
  by `open(..., "w")`, and that is hidden too.
- **Why:** `except Exception: pass` swallows everything: permission errors, a locked file, a full disk,
  bugs.
- **Fix direction:** catch the errors you expect (`OSError`) and show them (status bar, or the
  `logging` module). Log unexpected ones with `logging.exception`. Combine with the safe-write idea
  from [write-truncates-before-content](#write-truncates-before-content).
- **Concept:** specific exception types versus catch-all; the `logging` module.

### plaintext-save-drops-formatting

**Saving as anything other than `.html` silently throws away formatting and images** · Severity:
medium · Difficulty: advanced · Status: **New app**

- **Where:** Save As filter [pad.py:1584-1585](../pad.py#L1584-L1585); `_write`
  [pad.py:1599-1602](../pad.py#L1599-L1602).
- **What happens:** make text bold, insert an image, save as `note.txt` (or type `note.md`), reopen.
  Plain text only. Each image became an invisible U+FFFC character; tables became one cell per line.
  Ctrl+S on any file opened as `.txt` does the same every time.
- **Why:** every extension except `.html`/`.htm` is written with `toPlainText()`, with no warning.
- **Fix direction:** in `pad.py`, at most warn before a lossy save. Qt's `toMarkdown()` is not a fix:
  on this Qt 5.15.2 it loses or corrupts content (underline becomes italic, tables cannot be re-read,
  nothing is escaped).
- **Concept:** data formats and lossy conversion.
- **Solved by:** the note's Markdown text is the source of truth, so saving writes exactly what you see
  ([ADR 0001](decisions/0001-markdown-vault.md) and [ADR 0002](decisions/0002-plain-markdown-editor.md)); milestones M2 and M4.

### open-non-utf8-leaves-tab

**A file that fails to open leaves an empty tab behind** · Severity: low · Difficulty: starter ·
Status: **pad.py fix**

- **Where:** `new_tab` [pad.py:1463-1473](../pad.py#L1463-L1473); `_load_into`
  [pad.py:1552-1565](../pad.py#L1552-L1565); `new_canvas_tab` [pad.py:1446-1461](../pad.py#L1446-L1461).
- **What happens:** open a `.txt` saved in Windows-1252 (ANSI) containing `é`. An error box appears and
  an empty "untitled" tab remains. Bad JSON in a `.canvas`, a permission error, or a file deleted
  after picking does the same.
- **Why:** both methods add the tab *before* reading the file, and the `except` branch does not remove
  it.
- **Fix direction:** read first, create the tab only on success (or remove it in the `except` branch).
  If you add an encoding fallback, note that `errors="replace"` destroys the original bytes when the
  file is saved again, so warn the user.
- **Concept:** text encodings (UTF-8 vs cp1252); validate first, then cause side effects.

---

## App lifecycle

### edit-actions-none-editor-crash

**Edit menu, Ctrl+C, Ctrl+Y and Print crash the app on a canvas or collab tab** · Severity: high ·
Difficulty: starter · Status: **M0**

- **Where:** Edit actions [pad.py:1241-1247](../pad.py#L1241-L1247); `print_doc`
  [pad.py:1610-1614](../pad.py#L1610-L1614); `current_editor` [pad.py:1215-1217](../pad.py#L1215-L1217).
- **What happens:** open a Canvas tab, click empty canvas, press Ctrl+C (or Ctrl+Y, or choose
  Edit > Undo from the menu). The app vanishes with no message. Verified for Edit > Undo, Ctrl+Y and
  Ctrl+C; Cut, Paste and Select All use the same code. Print crashes only after you accept the print
  dialog. (Ctrl+Z itself does not crash; see
  [canvas-undo-shortcut-ambiguous](#canvas-undo-shortcut-ambiguous).) Whether the keys reach these
  actions while a Collab web page has focus is not yet verified; the menu items do crash there.
- **Why:** the actions are lambdas like `lambda: self.current_editor().copy()`. `current_editor()`
  returns `None` for non-note tabs, so this becomes `None.copy()` and raises `AttributeError`. The
  format methods already guard with `if not e: return`; these do not.
- **Fix direction:** route these actions through one small method that fetches the editor and returns
  early when there is none. Better: enable or disable them in `on_tab_change`
  ([pad.py:1525](../pad.py#L1525)), which also runs when the last tab closes.
- **Concept:** `None` checks; why chained calls in lambdas hide errors; extracting a helper function.

### closed-tabs-never-deleted

**Closed tabs live on: a canvas closed with "Discard" still autosaves** · Severity: medium ·
Difficulty: intermediate · Status: **pad.py fix**

- **Where:** `close_tab` [pad.py:1509-1523](../pad.py#L1509-L1523); autosave timer
  [pad.py:1024-1027](../pad.py#L1024-L1027); `_auto_save` [pad.py:1052-1066](../pad.py#L1052-L1066).
- **What happens:** open a saved canvas, add a card, close the tab within 2 seconds and choose Discard.
  Wait 2 seconds, reopen: the card is there. The status bar even shows "Auto-saved" for the closed
  tab. Every closed tab also stays in memory until the window closes.
- **Why:** `QTabWidget.removeTab()` removes the page from the tab bar but does not delete the widget.
  Its timer keeps running.
- **Fix direction:** when a tab is removed, stop its timers and schedule it for deletion with
  `deleteLater()`. Think about what "Discard" should mean when autosave exists. `closeEvent` has a
  similar gap (whether the timer can fire before quitting is not yet verified).
- **Concept:** object lifetime and cleanup; timers as delayed callbacks.

### new-window-garbage-collected

**File > New Window (Ctrl+N) disappears later, without a prompt** · Severity: medium · Difficulty:
intermediate · Status: **pad.py fix**

- **Where:** `new_window` [pad.py:1539-1540](../pad.py#L1539-L1540); server start in `__init__`
  [pad.py:1211-1212](../pad.py#L1211-L1212).
- **What happens:** press Ctrl+N. A second window appears and works. At an unpredictable moment
  (often seconds later) it disappears, and any unsaved text in it is lost. Its collab server keeps
  running.
- **Why:** `Pad().show()` keeps no reference to the new window. The window's lambdas refer back to it,
  forming a **reference cycle**, so it is not freed at once. Python's cyclic garbage collector frees
  it later, at a time that depends on how many objects have been created. `closeEvent` never runs, so
  the server it started is never stopped.
- **Fix direction:** keep a reference to every open window (a list somewhere long-lived), and remove it
  when the window closes. Start shared services like the server once per app, not once per window.
- **Concept:** object lifetime: reference counting versus the cyclic garbage collector.
- **Until fixed:** use tabs (Ctrl+T), not new windows.

### collab-server-orphan

**The collab server starts on every launch and keeps running after the app closes** · Severity:
medium · Difficulty: advanced · Status: **pad.py fix**

- **Where:** [pad.py:1477-1501](../pad.py#L1477-L1501); startup call
  [pad.py:1211-1212](../pad.py#L1211-L1212); shutdown call [pad.py:1823-1824](../pad.py#L1823-L1824).
- **What happens:** start and close sojunote. The `node` server is still running and still holds its
  port. The next launch's server then fails to start (port 3000 in use), invisibly, and Collab tabs
  talk to the old one. To see it, run in PowerShell:
  `Get-NetTCPConnection -LocalPort 3000 -State Listen`.
- **Why:** `npx` on Windows is a batch file, so the real process tree is
  `cmd.exe → node (npx) → cmd.exe → node (tsx) → node (start.ts)`. `terminate()` and `kill()` reach
  only the top `cmd.exe` (verified with the real collab-poc). The server also starts even if you never
  open a Collab tab, and its output goes to `DEVNULL`, so failures are invisible.
- **Fix direction:** start the server lazily, when the first Collab tab opens. On Windows, stop the
  whole process tree (`taskkill /PID <pid> /T /F` worked here; `psutil` is another route), or start
  `node` directly instead of through the batch wrapper. Send its output to a log file.
- **Concept:** the `subprocess` module; process trees; lazy initialisation.
- **Until fixed:** after closing the app, end the leftover `node.exe` processes (Task Manager, or
  `taskkill /PID <pid> /T /F` on the one listening on port 3000).

---

## Performance

### block-format-quadratic

**Opening a long note freezes the app; every typing pause rescans the whole note** · Severity: high
· Difficulty: advanced · Status: **New app**

- **Where:** `_apply_block_formats` [pad.py:303-338](../pad.py#L303-L338); load
  [pad.py:1552-1559](../pad.py#L1552-L1559).
- **What happens:** open a 5,000-line `.txt` in a visible window. The window stops responding for
  several seconds once the 120 ms timer fires (measured 6–10 s at 5,000 lines and 0.3–0.4 s at 1,000
  lines; numbers vary by run, the growth pattern does not). After that, every pause in typing walks
  the whole document again (about 78 ms at 20,000 lines).
- **Why:** the first pass edits *every* line (see the black-versus-`#0d0d0d` comparison in
  [block-format-undo-loop](#block-format-undo-loop)), as separate document changes. In a shown window
  each change triggers layout work, so total time grows roughly with the square of the line count:
  double the file, about four times the wait. In a hidden widget the same pass is fast, which can
  mislead a benchmark.
- **Fix direction (if you try it in `pad.py`):** only revisit lines that changed (the document's
  `contentsChange` signal gives position and length), and batch edits in one edit block. Caution:
  call `endEditBlock()` *before* resetting `_fmt_applying`, or opening a file will mark it modified.
- **Concept:** Big-O (O(n) versus O(n²)); measuring with `time.perf_counter`; incremental versus full
  recomputation.
- **Solved by:** plain-text editing with a highlighter, and the budget "no per-keystroke work that walks
  the whole document" ([ADR 0002](decisions/0002-plain-markdown-editor.md)); milestone M4.

### gutter-paint-from-top

**Line numbers repaint by walking from line 1 every time** · Severity: medium · Difficulty:
intermediate · Status: **pad.py fix**

- **Where:** `LineNumberGutter`, [pad.py:503-547](../pad.py#L503-L547); the loop
  [pad.py:531-546](../pad.py#L531-L546).
- **What happens:** turn on line numbers (Ctrl+L), open a 20,000-line file, scroll to the end, type.
  Each repaint costs roughly 55–60 ms (about 2.6–2.9 ms at 1,000 lines). Only costs anything while
  line numbers are visible. When measuring, let the document finish its layout first, or the numbers
  look misleadingly fast.
- **Why:** `paintEvent` starts at `document().begin()` and measures every line until it passes the
  bottom of the view. Every keystroke, scroll step and line-count change repaints.
- **Fix direction:** find the first visible line directly (the editor can tell you which text position
  is at the top-left of its viewport), start numbering from that line's number, and stop at the bottom
  of the view.
- **Concept:** Big-O; starting a loop in the right place; early exit.

### base64-images-in-html

**Note images are shrunk to 600 px and stored inside the note as base64 text** · Severity: low ·
Difficulty: intermediate · Status: **New app**

- **Where:** `insert_image`, [pad.py:1748-1769](../pad.py#L1748-L1769).
- **What happens:** insert a large photo and save as `.html`. The file grows by about 4/3 of the PNG
  size, and the photo's detail is permanently reduced to 600 px wide. (Saved as `.txt`, the image is
  dropped entirely.)
- **Why:** the image is scaled down, re-encoded as PNG (often larger than JPEG for photos, depending on
  the image) and embedded as base64, which is about 4/3 the binary size. Every save serializes all of
  it.
- **Fix direction:** keep the original file next to the note and reference it by a relative path; scale
  only for display.
- **Concept:** encodings (base64) and their overhead; files versus embedded data.
- **Solved by:** images live in the vault's `attachments/` folder, linked from Markdown (see the vault
  layout in [architecture](03-architecture.md) and [vault and files](features/vault-and-files.md));
  milestone M2.

### canvas-autosave-full-serialize

**Every canvas autosave re-encodes images whose original file is missing** · Severity: low ·
Difficulty: intermediate · Status: **New app**

- **Where:** `serialize` [pad.py:923-925](../pad.py#L923-L925); `CanvasImageItem.to_dict`
  [pad.py:733-745](../pad.py#L733-L745); `_auto_save` [pad.py:1052-1057](../pad.py#L1052-L1057).
- **What happens:** applies only to canvases whose images' original files are gone (moved, renamed, or
  opened on another PC). Then every save re-encodes each such image: about 10 ms for a plain
  600×400 image, about 28 ms for a photo-like one; 10 photo-like images took about 250 ms per save, a
  quarter-second freeze 2 seconds after every nudge.
- **Why:** the whole scene is serialized on the UI thread each time, and `to_dict` re-encodes pixels to
  PNG and base64 whenever the stored path does not exist. The 2-second debounce already exists.
- **Fix direction:** cache each image's encoded bytes once (they don't change), or store images as
  files.
- **Concept:** caching (memoisation); the cost of repeated work.
- **Solved by:** images become file nodes in the vault ([ADR 0006](decisions/0006-json-canvas.md));
  milestone M11.

---

## Design

### single-file-untestable

**One 1,850-line file mixes UI and logic, so testing needs Qt for everything** · Severity: medium ·
Difficulty: advanced · Status: **New app**

- **Where:** all of [pad.py](../pad.py) (lines 1–1850).
- **What happens:** try to test "save then load a canvas gives the same items" without PyQt5 and a
  `QApplication`. You can't: file I/O, serialization and find/replace live inside widget methods. CI
  does not install PyQt5, so `import pad` would fail there, and there are no tests at all.
- **Why:** no logic is separated from the user interface. Tests are still *possible* with a
  `QApplication` on the offscreen platform (a canvas round-trip test passed that way), but they are
  heavier and blocked in CI as configured. A tiny test would have caught
  [stroke-setbrush-crash](#stroke-setbrush-crash) at once.
- **Fix direction:** a `core/` package of plain Python (no Qt imports) with unit tests, and a thin
  `ui/` layer that displays and forwards actions. Move one piece at a time, with a test each time.
- **Concept:** modules and packages; separation of concerns; unit testing with pytest.
- **Solved by:** the new package layout ([ADR 0004](decisions/0004-core-ui-split.md), and the
  [architecture](03-architecture.md)); milestones M1–M3.

### html-storage-vs-vault

**Qt's HTML is the storage format, which conflicts with the Markdown vault** · Severity: medium ·
Difficulty: advanced · Status: **New app**

- **Where:** load [pad.py:1556-1559](../pad.py#L1556-L1559); save
  [pad.py:1599-1602](../pad.py#L1599-L1602); block backgrounds
  [pad.py:307-338](../pad.py#L307-L338); headings [pad.py:1771-1775](../pad.py#L1771-L1775);
  checkboxes [pad.py:1746](../pad.py#L1746), [pad.py:385-386](../pad.py#L385-L386); find/replace
  [pad.py:608-610](../pad.py#L608-L610); canvas cards store HTML [pad.py:716](../pad.py#L716),
  [pad.py:721](../pad.py#L721).
- **What happens:** save a formatted note as `.html` and open it in a text editor. Every paragraph
  carries inline margins, indents and `background-color:#0d0d0d`; formatted runs carry
  `<span style=...>`. Headings are font sizes, checkboxes are `☐`/`☑` characters.
- **Why:** the document's rich-text model is the data. None of it maps cleanly to Markdown headings,
  task lists or `[[wikilinks]]`, which the link graph and AI features need to parse.
- **Fix direction:** make the Markdown text the source of truth and derive display styling from it.
- **Concept:** data model design; source of truth versus derived view.
- **Solved by:** [ADR 0001](decisions/0001-markdown-vault.md) (Markdown vault) and [ADR 0002](decisions/0002-plain-markdown-editor.md) (source-mode editor). Legacy `.html` notes get an import path in milestone M7.

### magic-numbers-and-colours

**Colours, fonts and sizes are repeated as raw values across the file** · Severity: low · Difficulty:
starter · Status: **New app**

- **Where:** colour constants [pad.py:41-47](../pad.py#L41-L47). Repeats: accent `#66bb6a` at
  [175](../pad.py#L175), [180](../pad.py#L180), [193](../pad.py#L193), [198](../pad.py#L198),
  [709](../pad.py#L709); card colour `#1e2030` at [656](../pad.py#L656), [720](../pad.py#L720),
  [892](../pad.py#L892), [894](../pad.py#L894); pen colour `#e0e0e0` at [764](../pad.py#L764),
  [786](../pad.py#L786), [805](../pad.py#L805), [988](../pad.py#L988); `Consolas` at 9 places
  ([182](../pad.py#L182) … [1405](../pad.py#L1405)); heading sizes at
  [1274-1276](../pad.py#L1274-L1276) and [1399-1401](../pad.py#L1399-L1401); stylesheet applied twice
  at [1186](../pad.py#L1186) and [1843](../pad.py#L1843).
- **What happens:** to change the accent colour you must find and edit five places, and you will
  probably miss one.
- **Why:** values were typed where they were needed. A constant named `ACCENT` exists
  ([pad.py:46](../pad.py#L46)) but holds dark grey `#2a2a2a`; the green actually used as the accent
  has no name at all. The [card border bug](#card-selection-border-always) is also a raw number
  standing in for a named value. Applying the stylesheet twice is redundant, not harmful.
- **Fix direction:** gather theme values in one place and heading levels in one table; refer to names
  everywhere; apply the stylesheet once.
- **Concept:** constants; dictionaries or dataclasses as configuration; DRY.
- **Solved by:** `ui/theme.py` holds the palette and stylesheet in one place ([ADR 0004](decisions/0004-core-ui-split.md)); milestone M4.
