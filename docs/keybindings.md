# Keybindings

This page is the **single source of truth** for sojunote's keyboard shortcuts. Every feature spec
uses these exact keys. In code, every key on this page is bound in exactly one place,
`sojunote/ui/keymap.py` (see [Why one registry](#why-one-registry)).

The keys are for the **new app** (PySide6). The legacy `pad.py` keeps its own shortcuts until it is
retired; they are listed in [Current state](02-current-state.md#keyboard-shortcuts-today).

**Words used on this page** (also in the [glossary](glossary.md)):

- A **key sequence** is a key plus its modifiers, written the way Qt writes it, such as `Ctrl+Shift+H`.
- A **command** is one thing the app can do, such as "bold". Each command has a short **command id**
  (`format.bold`) that the registry, menus and command palette all use.
- **Scope** says where a key works:
  - **Window**: anywhere in the main window.
  - **Note**: only when the current tab is a note. On other tabs the command is disabled, so it
    can't crash (see [edit-actions-none-editor-crash](known-issues.md#edit-actions-none-editor-crash)).
  - **Page decides**: one window binding that asks the current tab (note, canvas, graph) to do its
    own version of the command, for example zoom.
  - **Widget**: handled by the focused widget itself, not by a window shortcut.
- **Milestone** is when the key arrives. IDs match the [roadmap](05-roadmap.md).

## Files and tabs

| Key | Command | Command id | Scope | Milestone |
|-----|---------|------------|-------|-----------|
| `Ctrl+N` | New note | `note.new` | Window | M7 |
| `Ctrl+Shift+N` | New canvas | `canvas.new` | Window | M11 |
| `Ctrl+O` | Quick switcher: open a note by name | `nav.quick_switcher` | Window | M7 |
| `Ctrl+P` | Command palette | `nav.command_palette` | Window | M7 |
| `Ctrl+S` | Save now (autosave also runs) | `file.save` | Page decides | M4 |
| `Ctrl+W` | Close tab (flushes any pending save first) | `tab.close` | Window | M4 |
| `Ctrl+Tab` | Next tab | `tab.next` | Window | M4 |
| `Ctrl+Shift+Tab` | Previous tab | `tab.prev` | Window | M4 |
| `Ctrl+Q` | Quit | `app.quit` | Window | M4 |

## Headings

| Key | Command | Command id | Scope | Milestone |
|-----|---------|------------|-------|-----------|
| `Ctrl+1` … `Ctrl+6` | Set the current line(s) to heading level 1–6. Pressing the same level again returns the line(s) to body text | `heading.set_1` … `heading.set_6` | Note | M5 |
| `Ctrl+0` | Body text (remove the heading) | `heading.clear` | Note | M5 |
| `Alt+Shift+Right` | Demote heading one level (`##` → `###`) | `heading.demote` | Note | M5 |
| `Alt+Shift+Left` | Promote heading one level (`###` → `##`) | `heading.promote` | Note | M5 |

Exact behaviour, including multi-line selections and where the caret ends up, is in the
[editor spec](features/editor.md#heading-commands).

## Formatting and inserting

| Key | Command | Command id | Scope | Milestone |
|-----|---------|------------|-------|-----------|
| `Ctrl+B` | Bold: wrap or unwrap `**` | `format.bold` | Note | M5 |
| `Ctrl+I` | Italic: wrap or unwrap `*` | `format.italic` | Note | M5 |
| `Ctrl+Shift+H` | Highlight: wrap or unwrap `==` | `format.highlight` | Note | M5 |
| `Ctrl+E` | Inline code: wrap or unwrap `` ` `` | `format.code` | Note | M5 |
| `Ctrl+Shift+K` | Code block (fenced with ```` ``` ````) | `insert.code_block` | Note | M5 |
| `Ctrl+K` | Insert `[[link]]` | `insert.link` | Note | M5 |
| `Ctrl+Enter` | Toggle task checkbox `- [ ]` / `- [x]` | `task.toggle` | Note | M5 |
| `Ctrl+Click` on a `[[link]]` | Follow the link (create the note if it doesn't exist) | `link.follow` | Widget (editor mouse handler) | M8 |

`Ctrl+Enter` means the main Enter key. Qt calls that key **Return**; to Qt, "Enter" is the
**numeric keypad** Enter. Bind both `Ctrl+Return` and `Ctrl+Enter` to the one `task.toggle` command
(one command with two sequences is still one owner). See [Verification](#verification).

## Find and search

| Key | Command | Command id | Scope | Milestone |
|-----|---------|------------|-------|-----------|
| `Ctrl+F` | Find in note | `find.open` | Page decides | M5 |
| `Ctrl+H` | Find and replace in note | `find.replace` | Note | M5 |
| `Ctrl+Shift+F` | Search the whole vault | `search.vault` | Window | M9 |

Inside the find bar these are **widget** keys, not registry entries: `Enter` finds the next match,
`Shift+Enter` the previous one, `Esc` closes the bar and returns focus to the note. `F3` /
`Shift+F3` (Qt's standard Find Next / Find Previous on Windows) also work while the bar is open.

## Panels and views

| Key | Command | Command id | Scope | Milestone |
|-----|---------|------------|-------|-----------|
| `Ctrl+Shift+E` | Toggle the file panel | `panel.files` | Window | M7 |
| `Ctrl+Shift+O` | Toggle the outline panel | `panel.outline` | Window | M6 |
| `Ctrl+Shift+B` | Toggle the backlinks panel | `panel.backlinks` | Window | M8 |
| `Ctrl+G` | Graph view | `view.graph` | Window | M10 |
| `Ctrl+=` | Zoom in | `view.zoom_in` | Page decides | M4 |
| `Ctrl+-` | Zoom out | `view.zoom_out` | Page decides | M4 |
| *(no key)* | Reset zoom: View menu or command palette | `view.zoom_reset` | Page decides | M4 |
| `Ctrl+L` | Toggle line numbers | `view.line_numbers` | Note | M5 |

Reset zoom has no key because `Ctrl+0` belongs to headings. Zoom in should also accept `Ctrl++`
as a second sequence on the same command; see [Verification](#verification).

How `Ctrl+Shift+O` moves keyboard focus is in the [outline spec](features/outline-sidebar.md#keybindings).

## Undo, redo and deleting

| Key | Command | Owner | Milestone |
|-----|---------|-------|-----------|
| `Ctrl+Z` | Undo | **Widget.** In a note, the editor's own undo stack. On a canvas, the canvas's own shortcut, active only while the canvas has focus. **No window-level binding.** | M4 (note), M11 (canvas) |
| `Ctrl+Shift+Z` | Redo | Same as Undo | M4 (note), M11 (canvas) |
| `Ctrl+Y` | Redo (note editor) | Widget: the note editor's built-in handling | M4 |
| `Delete` | Canvas: remove the selected items, only when no card text is being edited | Widget: the canvas's key handler | M11 |

These keys are listed in the registry with their owner, so the uniqueness test can see them, but
`keymap.py` does not create window actions for them. The reason is
[canvas-undo-shortcut-ambiguous](known-issues.md#canvas-undo-shortcut-ambiguous): in `pad.py` a
window "Undo" action and the canvas's own `Ctrl+Z` shortcut were both active, so Qt ran neither.

## Proposed, awaiting owner review

Other specs have flagged these. They are **not** part of the keymap yet.

| Key | Where | Proposed by |
|-----|-------|-------------|
| `Esc` | Canvas: stop editing a card, clear the selection | [canvas spec](features/canvas.md) |
| `Enter` | Canvas: start editing the selected card | [canvas spec](features/canvas.md) |
| `Space` + drag | Canvas: pan | [canvas spec](features/canvas.md) |
| `Backspace` | Canvas: second "remove selected" key (same "not while editing" rule) | [canvas spec](features/canvas.md) |
| `Ctrl+Y` | Canvas redo, to match the note editor | [canvas spec](features/canvas.md) |
| `Ctrl+F` in the graph | Focus the graph's filter box (works because `Ctrl+F` is "Page decides") | [graph spec](features/graph-view.md) |
| `Esc` in the graph | Clear the filter box | [graph spec](features/graph-view.md) |

## Why one registry

### The bug in `pad.py`

In `pad.py`, `Ctrl+B`, `Ctrl+I`, `Ctrl+U`, `Ctrl+K` and `Ctrl+Shift+K` do nothing while the toolbar
is visible, which is the default. Each key was given to **two separate `QAction` objects**: one built
for the menu ([pad.py:1270](../pad.py#L1270)) and another built for the toolbar
([pad.py:1362](../pad.py#L1362), [pad.py:1385](../pad.py#L1385)). Both were window-wide. When two
active shortcuts match the same key, Qt cannot choose between them, so it logs
`QAction::event: Ambiguous shortcut overload: Ctrl+B` and runs **neither**.

The full write-up is in [known-issues.md#duplicate-format-shortcuts](known-issues.md#duplicate-format-shortcuts).
The canvas has the same problem with `Ctrl+Z`
([pad.py:812](../pad.py#L812) against [pad.py:1241](../pad.py#L1241)).

Nothing warned about the clash while writing the code. Shortcuts were set in about a dozen
places, and the bug only appeared at run time, as a log line.

### How `ui/keymap.py` prevents it

1. **One table.** `keymap.py` holds one list of commands. Each entry has a command id, a label, its
   key sequence(s), a scope and its milestone, which is the same information as the tables above.
   The data might look like this (illustration only, not the finished module):

   ```python
   Binding("format.bold", "Bold", ["Ctrl+B"], scope="note")
   Binding("task.toggle", "Toggle task", ["Ctrl+Return", "Ctrl+Enter"], scope="note")
   ```

2. **One `QAction` per command.** A single function creates every `QAction` from the table and
   adds it to the main window. Menus, toolbars and the command palette **reuse that same action
   object**. Qt allows one `QAction` to appear in many places, and it then counts as one shortcut,
   not two. That was the fix hint for the `pad.py` bug.
3. **Duplicates fail early and loudly.** When the table is loaded, the code checks that no key
   sequence appears twice and that no command id appears twice. If one does, it raises an error at
   startup, so the problem shows up straight away instead of as a silent no-op.
4. **A test keeps it that way.** A pytest test loads the table and asserts:
   - every key sequence parses, meaning `QKeySequence(k).count() == 1` and `toString()` gives back
     the same text;
   - no sequence is used twice, including the widget-owned ones such as `Ctrl+Z`;
   - every command id is unique.
5. **"Page decides" instead of two bindings.** When one key should mean different things on
   different tabs (zoom, `Ctrl+S`, `Ctrl+F`), there is still **one** action. Its handler asks the
   current tab to do the work, for example `current_tab.zoom_in()`, and is disabled when the tab
   can't do it. A tab never registers a second window shortcut for the same key.

The command palette (M7) lists the same table, so every command can also be found by name and
needs no key. Menus show the key next to the label automatically, because they display the
action's own shortcut.

## Verification

All checks below were run on 2026-10-28 on this machine with **PyQt5 5.15.11 / Qt 5.15.2**,
Python 3.13.14. The new app targets PySide6 (Qt 6), which is **not installed**, so **every result
below is not yet verified on Qt 6**. The keymap test in step 4 above re-checks parsing on PySide6
automatically once M5 exists.

### Every key string parses

`QKeySequence(k)` was built for every key on this page. Each one gave `count() == 1`, and
`toString()` returned the same text for each, with one exception: `"Delete"` is normalised to
`"Del"`. Write `Del` in the registry so the round-trip check passes.

### Collisions with Qt's standard keys on Windows

`QKeySequence.keyBindings(StandardKey)` was printed on the native `windows` platform:

| Our key | Qt standard key on Windows | Same meaning? | Verdict |
|---------|---------------------------|---------------|---------|
| `Ctrl+N`, `Ctrl+O`, `Ctrl+S` | New, Open, Save | Yes (Open here opens the quick switcher) | Fine |
| `Ctrl+W` | Close (`Ctrl+F4`, `Ctrl+W`) | Yes | Fine |
| `Ctrl+Tab` | NextChild (`Ctrl+Tab`, `Ctrl+F6`) | Yes | Fine |
| `Ctrl+Shift+Tab` | PreviousChild (`Ctrl+Shift+Backtab`, `Ctrl+Shift+F6`) | Yes | Fine. A test fired our `Ctrl+Shift+Tab` action with a synthetic `Key_Tab` event and also with a `Key_Backtab` event |
| `Ctrl+B`, `Ctrl+I` | Bold, Italic | Yes | Fine |
| `Ctrl+F`, `Ctrl+H` | Find, Replace | Yes | Fine |
| `Ctrl+-` | ZoomOut | Yes | Fine |
| `Ctrl+=` | ZoomIn is `Ctrl++`, a **different** sequence | Yes | Add `Ctrl++` as a second sequence on `view.zoom_in` (see below) |
| `Ctrl+Z`, `Ctrl+Shift+Z`, `Ctrl+Y` | Undo (`Ctrl+Z`, `Alt+Backspace`); Redo (`Ctrl+Y`, `Alt+Shift+Backspace`, `Ctrl+Shift+Z`) | Yes | Fine; widget-owned |
| `Del` | Delete | Yes | Fine |
| **`Ctrl+P`** | **Print** | **No** | **Flagged.** sojunote uses it for the command palette, as Obsidian and VS Code do. sojunote has no print command planned, so nothing is lost. `pad.py` used `Ctrl+P` for Print |
| **`Ctrl+G`** | **FindNext** (with `F3`) | **No** | **Flagged.** sojunote uses it for the graph view. Find next uses `Enter` / `F3` inside the find bar |

These standard keys have **no** binding on Windows: Quit and SaveAs. So `Ctrl+Q` must be set
explicitly, not taken from `QKeySequence.Quit`. Every other key on this page (`Ctrl+0`…`Ctrl+6`,
`Ctrl+E`, `Ctrl+K`, `Ctrl+L`, `Ctrl+Shift+…`, `Alt+Shift+Left/Right`) has no standard binding on
Windows.

### Does the key reach the window, or does the editor keep it?

A window-level `QAction` was created for each key, focus was put in a `QPlainTextEdit`, and a
synthetic key press was sent (offscreen platform, where the test window is active):

- **Every key in the tables fired its window action** while the editor had focus, except the three
  below. None of them changed the editor's text.
- **`Ctrl+Z`, `Ctrl+Shift+Z` and `Ctrl+Y` did not fire the window action.** The editor keeps them
  for its own undo and redo. That is why the note editor needs no window binding for undo.
- **Two actions on one key** (`Ctrl+B` twice) fired **neither**, which reproduces the `pad.py` bug.
- `Ctrl+Return` with no action bound left the editor's text unchanged, so the editor does not
  insert a line break for it.

Alternate sequences on one action:

| Synthetic key press | Fires |
|---------------------|-------|
| `Key_Equal` + Ctrl | the `Ctrl+=` sequence |
| `Key_Plus` + Ctrl + keypad | the `Ctrl++` sequence (numeric keypad plus) |
| `Key_Plus` + Ctrl + **Shift** | **neither** `Ctrl+=` nor `Ctrl++` |
| `Key_Return` + Ctrl | `Ctrl+Return` |
| `Key_Enter` + Ctrl + keypad | `Ctrl+Enter` only; it did **not** fire `Ctrl+Return` |

So: give `view.zoom_in` both `Ctrl+=` and `Ctrl++`, and give `task.toggle` both `Ctrl+Return` and
`Ctrl+Enter`.

### Not yet verified

These checks used **synthetic** key events. Which Qt key a **physical** key press produces on
Windows was not tested. Check these by hand in M5:

- Physical `Ctrl+=` and `Ctrl+Shift+=` on your keyboard layout.
- Physical `Ctrl+Shift+Tab`.
- **Windows input-language hotkeys.** If more than one keyboard language is installed, Windows can
  use `Left Alt+Shift` (switch input language) or `Ctrl+Shift` (switch keyboard layout) as hotkeys.
  Whether that interferes with `Alt+Shift+Left/Right` or the `Ctrl+Shift+…` keys is **not verified**.
  If it does, flag it here; don't silently change the key.
- **Tests and the active window.** A `QShortcut` / `QAction` shortcut only fires for the **active**
  window. On the native Windows platform with an invisible test window, the shortcuts did not fire
  (qt.md §2). UI tests should either activate the window first or call the command function
  directly.

### Notes for PySide6

- In Qt 6, `QAction` and `QShortcut` live in the **QtGui** module, not QtWidgets
  ([QAction](https://doc.qt.io/qt-6/qaction.html), [QShortcut](https://doc.qt.io/qt-6/qshortcut.html)).
  So the import is `from PySide6.QtGui import QAction, QKeySequence, QShortcut`. In PyQt5 they were
  in `QtWidgets`.
- A `QAction`'s default shortcut context is `Qt::WindowShortcut` (Qt 6 QAction docs). The
  `activatedAmbiguously` signal on `QShortcut` is how Qt reports a clash. Connecting it to a log
  message is a cheap extra safety net.
