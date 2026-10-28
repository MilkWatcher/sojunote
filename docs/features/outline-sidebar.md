# Feature: outline sidebar

## Summary

A collapsible panel beside the editor shows the current note's headings as a tree. Click a heading,
or select it and press Enter, to jump there. The tree updates shortly after you stop typing, and it
highlights the heading whose section the caret is in. Code blocks are ignored, so a `# comment`
inside a fenced code block never shows up as a heading.

Terms used here (all in the [glossary](../glossary.md)):

- An **outline** is the list of a note's headings, nested by level.
- A **panel** is a side area of the main window that can be shown or hidden.
- A **splitter** (`QSplitter`) is a Qt widget that places widgets side by side with a draggable
  divider.
- A **block** is one line in the editor (see the [editor spec](editor.md)).
- **Debounce** means waiting until the user pauses, then doing the work once.

## Milestone(s)

| Milestone | What this spec delivers |
|-----------|-------------------------|
| **M6** Outline sidebar | `ui/outline_panel.py`: the panel, the live tree, jump-to-heading, current-heading highlight, keyboard navigation, debounced refresh |
| M6 stretch | Section folding (see [Stretch: section folding](#stretch-section-folding)) |

It depends on M3 (`core.markdown` heading parser), M4 (editor and main window) and M5 (keymap
registry).

## User stories

- As a writer of long notes, I see the structure of my note at a glance and jump to any section in
  one click.
- As a keyboard user, I press `Ctrl+Shift+O`, arrow to a heading, press Enter, and I'm there with
  the caret in the text, ready to type.
- As I restructure a note with `Ctrl+1`…`Ctrl+6`, the outline follows within a moment, without
  slowing my typing.
- As someone who wants a quiet screen, I hide the panel with the same key, and the editor takes the
  full width.

## Behaviour

### Where it lives and how it shows and hides

- The outline is a panel on the **right** side of the main window, next to the tabs. In M8 the
  backlinks panel joins it on the right (see Open questions); the file panel (M7) is on the left.
- `Ctrl+Shift+O` behaves like this:

  | Panel state | `Ctrl+Shift+O` does |
  |-------------|---------------------|
  | Hidden | Show it **and** move keyboard focus into the tree |
  | Shown, focus elsewhere (e.g. in the editor) | Move focus into the tree |
  | Shown, focus in the tree | Hide it and return focus to the editor |

  So one key both opens the panel for keyboard use and closes it. It is still a single command,
  `panel.outline`, in [keybindings](../keybindings.md).
- When hidden, the panel takes **no** width.
- Its width can be changed by dragging the divider. Dragging the divider all the way to the edge
  counts as hiding it. The next `Ctrl+Shift+O` brings it back at its last width.
- Whether it is shown, and its width, are remembered across restarts in the app settings (not per
  note).

### What the tree shows

- One item per heading in the current note, in document order. Each heading is nested under the
  nearest heading **above** it with a **lower** level number.
  - Skipped levels are fine: an H3 directly after an H1 sits under the H1.
  - Headings before the first H1 (for example a note that starts with `##`) are top-level items.
- The item text is the heading's content: the leading `#` markers and spaces are removed, and so is
  an optional closing run of `#` (CommonMark allows `## Title ##`).
- An empty heading (`##` alone) is shown as a dim "(empty heading)" so it can still be found.
- A heading counts only if it is a real Markdown ATX heading:
  - up to 3 spaces, then 1–6 `#`, then a space or tab, or the end of the line;
  - `#tag` and `#######` are not headings.
- Headings **inside fenced code blocks** (```` ``` ```` or `~~~`) are skipped. This uses the same
  fence rule as the editor and `core.markdown`: the closing fence must use the same character and be
  at least as long as the opening one.
- A note with no headings shows a short placeholder: "No headings. Use Ctrl+1…Ctrl+6 to add one."
- On a tab that isn't a note (canvas, graph), the panel shows "Outline is available for notes."
- All items start expanded. You can collapse an item with the mouse or the `Left` key.

### When it updates

- **While typing:** the outline refreshes **once, about 300 ms after you stop typing** (debounced).
  It never refreshes on every keystroke.
- **When switching tabs or opening a note:** it refreshes **immediately** for the new note, and any
  pending refresh for the old note is cancelled.
- **If the headings didn't change** (same levels, text and lines), the tree is not rebuilt. That
  keeps your collapsed items and the scroll position. If they did change, the tree is rebuilt and
  items that were collapsed before stay collapsed. An item is matched by its path of heading texts.
- The refresh reads the editor's **current text in memory**, not the file on disk.

### Jumping to a heading

- **Mouse:** a single click on an item jumps to that heading. Focus goes to the editor so you can
  type straight away.
- **Keyboard:** `Up` and `Down` move the selection in the tree **without** jumping. `Enter` jumps
  and moves focus to the editor. `Esc` returns focus to the editor without jumping.
- **The jump itself:** the caret goes to the **start of the heading line**, and the editor scrolls
  so that line is **vertically centred**. Near the end of the note it may sit lower, because the
  editor can't scroll past the last line.
- **Stale positions.** If a refresh is pending when you jump, because you typed and then clicked
  within 300 ms, the outline refreshes **first** and then jumps. Line numbers from the last refresh
  may be out of date after edits.
- **Undo.** A jump moves the caret only. It never changes the text and adds no undo step.

### Highlighting the current section

- The tree item of the heading **at or above the caret's line** is shown as the current item. As you
  move through the note, it follows.
- If the caret is above the first heading, no item is current.
- If the current item is scrolled out of view in the tree, the tree scrolls to show it. It does
  **not** expand a collapsed parent.
- Highlighting the current item must **never** move the caret. That would be a feedback loop: caret
  moves → tree selection changes → caret jumps.

### Keyboard navigation in the tree

| Key (tree has focus) | Does |
|----------------------|------|
| `Up` / `Down` | Move the selection |
| `Left` | Collapse the item |
| `Right` | Expand the item |
| `Enter` (main or numpad) | Jump to the heading and focus the editor |
| `Esc` | Focus the editor without jumping |
| `Ctrl+Shift+O` | Hide the panel and focus the editor |

`Up`, `Down`, `Left`, `Right` and `Enter` are standard tree-widget keys, so they are **widget keys**
and are not in the keymap registry. `Esc` is handled by the panel.

## Keybindings

From [keybindings.md](../keybindings.md):

| Key | Command | Milestone |
|-----|---------|-----------|
| `Ctrl+Shift+O` | Toggle the outline panel (with the focus behaviour above) | M6 |
| `Ctrl+1` … `Ctrl+6`, `Ctrl+0`, `Alt+Shift+Left/Right` | Change headings in the editor. The outline reflects them after the debounce | M5 |

## Data & formats

- **Input:** the current note's text. The headings come from **`core.markdown`** (M3), which is pure
  Python. For each heading it returns:
  - the level (1–6);
  - the text;
  - the line number (0-based), which equals the editor's **block number**.
- **Line numbers must match block numbers.** In `QPlainTextEdit`, one block is one `\n`-separated
  line. Two traps:
  - Split the text with `text.split("\n")`, **not** `str.splitlines()`. `splitlines()` also splits
    on other characters such as U+2028, `\x0b` and `\x0c`
    ([Python docs](https://docs.python.org/3/library/stdtypes.html#str.splitlines)), and that would
    shift every line number after one of them.
  - `toPlainText()` turns a U+2028 inside a line into `\n`. Verified: a one-block document
    containing `a b` came back as `"a\nb"`. With such a character in the note, line numbers
    from `toPlainText()` would be one too high after it. Use the **same text source as saving**.
    The [editor spec](editor.md#data--formats) leaves open `toPlainText()` versus
    `toRawText().replace(" ", "\n")`, and the second keeps U+2028 inside its line. The trap is
    rare, but a test should cover it.
- **Settings** (app-wide, in the settings file outside the vault): `outline_visible` (bool) and the
  splitter state (from `QSplitter.saveState()`, stored as base64 text).
- Nothing is written into the note or the vault.

## Implementation notes

These are pointers, not a solution. They were checked on PyQt5 5.15.11 / Qt 5.15.2 unless a Qt 6
doc is cited. PySide6 is not installed, so nothing was run on it.

**Panel container: `QSplitter`, not `QDockWidget`.** Both work in principle; qt.md §4 checked that
`QSplitter.setCollapsible` and `QDockWidget.toggleViewAction` exist. This spec picks `QSplitter`:

| | `QSplitter` | `QDockWidget` |
|-|-------------|---------------|
| Fits "minimal surface" (vision principle 3) | Yes. No title bar, no float or close buttons | It has a title bar and float/close buttons by default, which are extra work to hide |
| Hide → editor gets full width | **Verified:** after `hide()`, sizes went from `[249, 746]` to `[0, 1000]`. After `show()` they returned to `[249, 746]` | **Not verified** (qt.md §4) |
| Remember the width | **Verified:** `saveState()` → `restoreState()` brought back `[249, 746]` after the sizes were changed to `[400, 600]` | `QMainWindow.saveState()`; not tested |
| Learner complexity | One widget with children (opinion) | Dock areas, floating, tabified docks (opinion) |
| Movable or floating panels | No | Yes, but not needed (non-goal: no clutter) |

Layout sketch: the main window's central widget is a horizontal splitter
`[file panel | tabs | right panel]`. The right panel holds the outline, and later the backlinks.

**Tree widget:**

- Use `QTreeWidget` with `setHeaderHidden(True)`. Store the heading's line number on each item with
  `item.setData(0, Qt.UserRole, line)`. qt.md §4 found `QTreeWidget` simpler than
  `QTreeView` + `QStandardItemModel` for this (opinion; both work).
- Build the nesting with a **stack** of `(level, item)`. Pop while the top's level is ≥ the new
  heading's level, and add the new item under what remains. qt.md §4 verified this on a test note:
  Title → A → A.1, B, C.
- Signals, verified on the native Windows platform:
  - `itemClicked` fires on a single click.
  - `itemActivated` fires on `Enter` and on numpad `Enter`. It did **not** fire on a single click.
  - So connect the jump to **both** signals. A double-click fires both, which only jumps twice to
    the same place and is harmless.
  - `Left` collapsed a parent and `Right` expanded it. `Down` moved to the next item.
- Highlighting the current item with `setCurrentItem()` emits **only** `currentItemChanged`, not
  `itemClicked` or `itemActivated` (verified). Since the jump is connected only to the click and
  activate signals, highlighting can't move the caret.

**Debounced refresh:**

- Use a single-shot `QTimer` with a 300 ms interval, and call `start()` from the document's
  `contentsChange` signal. Each `start()` restarts the timer. Verified in qt.md §4: 8 keystrokes
  caused 0 rebuilds right away and 1 rebuild after 400 ms of idle time.
- On tab switch, stop the timer and refresh at once.
- If `timer.isActive()` when a jump is requested, stop it and refresh first. This fixes the stale
  block number problem noted in qt.md §4.

**Finding the current heading:**

- Keep the heading line numbers in a sorted list. On the editor's `cursorPositionChanged`, find the
  last heading at or before `textCursor().blockNumber()` with `bisect.bisect_right(lines, n) - 1`.
- Measured at about 0.1 µs per lookup over 400 headings, so it is safe to run on every caret move.
- Don't rebuild the tree here; only select an item.

**Jumping:**

- `QTextCursor(doc.findBlockByNumber(n))`, then `editor.setTextCursor(...)`, then
  `editor.centerCursor()`, then `editor.setFocus()`.
- Verified in qt.md §4: a jump to block 3013 put the first visible block at 2962, so it was centred.
- `centerCursor()` "Scrolls the document in order to center the cursor vertically"
  ([QPlainTextEdit, Qt 6](https://doc.qt.io/qt-6/qplaintextedit.html)).

**Keeping core and UI apart:** the panel calls `core.markdown` to get headings and only turns the
result into tree items. The heading regex and fence logic live in core, with tests, and are shared
with the link index (M8). Per [ADR 0004](../decisions/0004-core-ui-split.md), core never imports Qt.

## Performance budget

| What | Target | Evidence so far |
|------|--------|-----------------|
| Per keystroke | **No outline work** apart from restarting the timer | Debounce verified (qt.md §4) |
| Refresh after typing stops | Runs once per ~300 ms pause; **< 30 ms** for a 20,000-line note | Measured separately (PyQt5, offscreen): `toPlainText` 4.4 ms, pure-Python heading scan with fence tracking 7.4 ms (20,000 lines, 1.28 M characters, 400 headings), `QTreeWidget` build of 400 items 3.8 ms. Total about 16 ms. **Not measured end to end** |
| Earlier rescan via Qt blocks | — | 3,015 blocks in 3.9 ms (qt.md §4) |
| Current-heading highlight on caret move | **< 1 ms** | `bisect` lookup about 0.1 µs |
| Jump | Feels instant | One `findBlockByNumber` + `centerCursor` |

If a refresh ever exceeds the target, do the "headings unchanged → skip rebuild" check before
building items, then consider updating only the part of the note that changed. The
`contentsChange(position, removed, added)` signal gives the changed range. That is an optional
optimisation, not part of M6.

## Acceptance criteria

- [ ] `Ctrl+Shift+O` shows the panel and focuses the tree. Pressing it again with the tree focused
      hides the panel and focuses the editor. Pressing it while the editor has focus and the panel
      is shown moves focus to the tree.
- [ ] With the panel hidden, the editor uses the full window width.
- [ ] The panel's visibility and width survive an app restart.
- [ ] For the note `# Title` / `## A` / ```` ```bash ```` / `# comment` / ```` ``` ```` / `### A.1` /
      `## B`, the tree is Title → (A → A.1), B. `# comment` does not appear.
- [ ] `#tag` at the start of a line and `#######` are not shown as headings. `## Title ##` is shown
      as `Title`.
- [ ] Typing a new `## New` line makes it appear in the tree within about half a second of the last
      keystroke, and **not** while still typing. A test checks that there are no rebuilds right
      after the keystrokes and one after waiting.
- [ ] Switching tabs shows the new note's outline at once. A canvas tab shows the "available for
      notes" message.
- [ ] Clicking an item puts the caret at the start of that heading line, the line is vertically
      centred (not at the end of the note), and focus is in the editor.
- [ ] Arrow keys move through the tree without jumping. `Enter` jumps. `Esc` returns to the editor
      without jumping. `Left`/`Right` collapse and expand.
- [ ] Typing above a heading and clicking it within 300 ms still lands on the right heading.
- [ ] Moving the caret into a section highlights that section's heading. Highlighting never moves
      the caret.
- [ ] Collapsing an item, then typing body text (headings unchanged), keeps the item collapsed.
- [ ] A jump adds no undo step and doesn't mark the note modified.
- [ ] A note containing a U+2028 character before a heading still jumps to the correct line.
- [ ] The heading parser has pure-Python tests in `tests/` that don't import Qt.

## Out of scope

- Setext headings (a line underlined with `===` or `---`). Only `#` headings count; the editor's
  heading commands only create `#` headings.
- Drag-and-drop in the tree to reorder sections.
- Outlines of other notes, or of canvas cards.
- Showing tags, links or tasks in the outline.
- Remembering collapsed items per note across restarts (see Open questions).

## Stretch: section folding

**Folding** means hiding the lines of a section under its heading, without changing the text.

Behaviour (proposed):

- A fold control next to each heading, in the gutter or in the outline, hides every line after the
  heading up to the next heading of the **same or higher** level (lower or equal number), or the
  end of the note.
- Folding is view-only. The saved text is unchanged, and undo is unaffected.
- When something needs to show a hidden line, the section unfolds first. That covers a find match, a
  jump from the outline, and a jump from a link.

What has been verified (qt.md §5, PyQt5 / Qt 5.15.2):

- `block.setVisible(False)` followed by `document().markContentsDirty(start, length)` hides lines in
  `QPlainTextEdit`. The following heading moved up (top y 56 → 17), and the document shrank from 7
  to 4 lines.
- **`markContentsDirty` is required.** Without it, the document size and scrollbar stay stale.
- Pressing `Down` from the line above a folded range skipped the hidden lines.
- The text was unchanged: `toPlainText()` was identical.
- Visibility is not part of undo. It survived an edit elsewhere and two undos.
- The line-number gutter must skip blocks where `block.isVisible()` is false. The Code Editor
  example's loop already checks this (see the [editor spec](editor.md#implementation-notes)).

**Not verified (UNVERIFIED, from qt.md §5).** Test these before relying on folding:

- what happens when the user selects and deletes across a hidden range;
- fold markers drawn in a gutter;
- how the highlighter interacts with hidden blocks.

Also undecided:

- what happens to a fold when its heading line is edited or deleted;
- whether folds are remembered.

## Open questions

1. **Remember collapsed tree items (and folds) per note?** This would need a small per-note state
   store outside the vault, keyed by note path, and would have to survive renames. Proposed answer
   for M6: no. Collapsed state lasts only while the note is open.
2. **The right panel in M8:** outline and backlinks stacked (a vertical splitter), or as two tabs in
   one panel? Either way each keeps its own toggle key (`Ctrl+Shift+O`, `Ctrl+Shift+B`).
3. **Strip inline Markdown in item text?** For example, show `## **Bold** idea` as "Bold idea".
   That would be nicer, but it needs a small inline-marker stripper in core.
4. **Click behaviour:** should a single click only select and Enter or double-click jump, to make
   browsing easier? This spec says a single click jumps (like Obsidian's outline), which is not
   verified as the better choice.
5. **Default visibility on first run:** shown or hidden? Vision principle 3 ("features hide until
   needed") suggests hidden.
