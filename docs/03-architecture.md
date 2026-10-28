# Target architecture

This page describes how the **new** sojunote app is organised: its layers, its packages, how data
moves through it, and the rules that keep it fast, safe and testable. Today's app, `pad.py`, is
described in [Current state](02-current-state.md). The reasons behind the big choices are recorded
as decisions (ADRs) in [decisions/](decisions/).

> **Status.** Nothing on this page exists in code yet. It is the plan that milestones M1–M14 build
> towards (see the [roadmap](05-roadmap.md)). Where a claim was measured or checked, the source is
> named. Where it is only a plan, it says so.

## Contents

1. [The big picture: four layers](#1-the-big-picture-four-layers)
2. [Package layout](#2-package-layout)
3. [The dependency rule](#3-the-dependency-rule)
4. [The vault on disk](#4-the-vault-on-disk)
5. [Data flows](#5-data-flows)
6. [Threading model](#6-threading-model)
7. [Error handling policy](#7-error-handling-policy)
8. [Performance budgets](#8-performance-budgets)
9. [Testing strategy](#9-testing-strategy)
10. [Migration plan from pad.py](#10-migration-plan-from-padpy)
11. [Open questions](#11-open-questions)

---

## 1. The big picture: four layers

A **layer** is a group of modules with one job. Each layer may only use the layers below it.

```
 +--------------------+  +--------------------+  +------------------------+
 |  ui/               |  |  ai/               |  |  server/   (M13+)      |
 |  PySide6 widgets:  |  |  MCP server that   |  |  FastAPI web API for   |
 |  windows, panels,  |  |  lets Claude read  |  |  a browser client      |
 |  editor, canvas    |  |  and search notes  |  |                        |
 +---------+----------+  +---------+----------+  +-----------+------------+
           |  imports              |  imports                |  imports
           v                       v                         v
 +--------------------------------------------------------------------------+
 |  core/   pure Python, no Qt                                              |
 |  vault - markdown - links - search - graph_layout - canvas_model -       |
 |  settings                                                                |
 +-------------------------------------+------------------------------------+
                                       |  reads and writes files
                                       v
 +--------------------------------------------------------------------------+
 |  The vault: a normal folder of *.md notes, *.canvas pages, attachments/  |
 |  and .sojunote/index.db (a cache that can be deleted at any time)        |
 +--------------------------------------------------------------------------+
```

| Layer | Job | Knows about Qt? | Built in |
|-------|-----|-----------------|----------|
| `core` | Everything about notes as data: reading, writing, parsing, linking, searching, laying out graphs, canvas files, settings | **No** | M2, M3, then grows each milestone |
| `ui` | Everything you see and press: windows, tabs, the editor, panels, keybinds, the theme | Yes (PySide6) | M4 onwards |
| `ai` | An MCP server: a small program Claude Desktop or Claude Code starts, which offers "tools" such as *search notes* | No | M12 |
| `server` | A web API (FastAPI) so a browser can read and search the vault | No | M13–M14 |

**MCP** (Model Context Protocol) is a standard way for an AI app to call tools that another program
provides. **FastAPI** is a Python library for building web APIs. Both are explained in their ADRs:
[0005](decisions/0005-ai-via-mcp.md) and the roadmap.

The key idea: **`core` is the app.** The other three layers are different "front doors" onto the
same code. That is what lets the AI and the web server reuse years of work on the desktop app.

## 2. Package layout

The new app is a Python **package** (a folder of modules with an `__init__.py`) called `sojunote`,
next to the legacy `pad.py`. You run it with `python -m sojunote`.

```
pyproject.toml          project metadata, dependencies, tool settings (pytest, flake8)
sojunote/
  __init__.py
  __main__.py           entry point for "python -m sojunote": parse args, start the UI
  core/                 PURE PYTHON. No Qt imports (a test enforces this).
    __init__.py
    vault.py            Vault class: find, list, read and write notes; atomic save; naming rules; attachments
    markdown.py         Parse one note's text: headings (outline), code fences, wikilinks, tags, frontmatter
    links.py            LinkIndex: outgoing links, backlinks, resolving [[names]], unresolved links
    search.py           Full-text search with SQLite FTS5; cache file at <vault>/.sojunote/index.db
    graph_layout.py     Force-directed layout of the link graph (pure Python first)
    canvas_model.py     Load and save JSON Canvas files plus the strokes sidecar; legacy converter
    settings.py         App settings (vault path, theme, window state) as JSON in the user's config folder
  ui/                   PySide6 widgets. Thin: they display data and call core.
    __init__.py
    app.py              Creates the QApplication, installs the error hook and logging, opens the window
    main_window.py      Main window: tabs, panels (dock or splitter), menus, status bar
    theme.py            The ONE place for colours, fonts and the stylesheet
    keymap.py           The ONE registry of keyboard shortcuts (see keybindings.md)
    editor.py           Note editor built on QPlainTextEdit: text commands, autosave timer
    highlighter.py      QSyntaxHighlighter that styles Markdown and fenced code
    outline_panel.py    Tree of the current note's headings; click to jump
    file_panel.py       List or tree of the vault's notes
    quick_switcher.py   Ctrl+O: open a note by typing part of its name
    command_palette.py  Ctrl+P: run any command by name
    backlinks_panel.py  "What links here?" for the current note
    search_panel.py     Vault search results with snippets
    graph_view.py       Draws the note graph with QGraphicsView
    canvas_view.py      Canvas page: cards, files, links, groups, edges, strokes
  ai/
    __init__.py
    mcp_server.py       MCP server over core, talking over stdio
  server/               Later (M13): FastAPI app over core
tests/                  pytest. Core tests need no Qt.
pad.py                  The legacy app. Kept as the daily driver until the new app reaches parity (M11).
```

Notes on the layout:

- **One job per module.** If you can't describe a module in one line, it is doing too much.
- **`theme.py` and `keymap.py` exist because of real bugs in `pad.py`.** Colours and fonts are
  repeated in many places there (for example the accent green `#66bb6a` has no named constant), and
  five shortcuts are bound twice, which makes Qt refuse to run either one ("Ambiguous shortcut
  overload"; see [pad.py:1270](../pad.py#L1270) and [pad.py:1362](../pad.py#L1362)). One registry
  for each makes both mistakes impossible to repeat. The key list itself lives in
  [keybindings.md](keybindings.md).
- **Proposed dependency groups** (decided in M1): the core needs only the standard library
  (`sqlite3`, `json`, `re`, `pathlib`, `os`, `tempfile`). `pyproject.toml` can then offer optional
  extras such as `ui` (PySide6), `ai` (`mcp`) and `dev` (pytest, pytest-qt, flake8), so CI can test
  the core without installing Qt.

## 3. The dependency rule

```
ui      -> core        allowed
ai      -> core        allowed
server  -> core        allowed
core    -> ui/ai/server   NEVER
core    -> PySide6/PyQt5  NEVER
ui      -> ai/server      no (they are separate front doors)
```

**Why core must not import Qt:**

1. **Testable.** A core function takes plain values (strings, paths, lists) and returns plain values.
   A test can call it in a millisecond without creating a `QApplication` or a window. Today every
   test of `pad.py` would have to import PyQt5 and create a `QApplication`, because no logic is
   separated from widgets (research finding *single-file-untestable*).
2. **Reusable.** The MCP server (M12) and the FastAPI server (M13) run without any window. If
   `vault.py` imported Qt, both would need Qt installed just to read a text file.
3. **Survives toolkit changes.** `pad.py` is tied to PyQt5, whose bundled Qt 5.15.2 is out of
   support ([ADR 0003](decisions/0003-pyside6.md)). Code with no Qt imports never has to be ported
   again.

**How it is enforced:** a test (written in M1/M2) imports every `sojunote.core` module in a fresh
Python process and fails if `PySide6` or `PyQt5` appears in `sys.modules` afterwards. **`sys.modules`**
is Python's dictionary of every module imported so far. The check runs in a fresh process so other
tests that import Qt cannot hide a mistake.

**What crosses the boundary:** core returns plain data such as `str`, `list`, `dict`, small
`dataclasses` (simple classes that mostly hold fields) and `pathlib.Path`. The UI turns that data
into widgets. Core never receives a widget.

## 4. The vault on disk

A **vault** is one user-chosen folder. Everything in it is a normal file you can open elsewhere
([ADR 0001](decisions/0001-markdown-vault.md)).

```
MyVault/
  Inbox.md                      a note: UTF-8 Markdown, "\n" line endings
  Projects/
    sojunote.md                 notes can live in subfolders
  attachments/
    diagram.png                 images and other files that notes and canvases refer to
  Boards/
    Planning.canvas             a canvas page in JSON Canvas 1.0 format (ADR 0006)
    Planning.strokes.json       freehand strokes for that canvas (sidecar file)
  .sojunote/
    index.db                    search and link cache (SQLite). Safe to delete; rebuilt from the files.
```

| Item | Rule | Source |
|------|------|--------|
| Notes | `*.md`, UTF-8, `\n` line endings. The file name (without `.md`) is the note's title. | Brief / ADR 0001 |
| Links | Obsidian wikilinks: `[[Note]]`, `[[Note\|alias]]`, `[[Note#Heading]]`, embeds `![[img.png]]` | [obsidian.md/help/links](https://obsidian.md/help/links), [embeds](https://obsidian.md/help/embeds) |
| Names | Must be valid Windows file names and must avoid the characters Obsidian says may break links: `# \| ^ : %% [[ ]]`. Exact rules are set in M2. | [obsidian.md/help/links](https://obsidian.md/help/links), [Microsoft: naming files](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file) |
| Attachments | Images copied into `attachments/`, referenced by vault-relative path with `/` separators | [ADR 0006](decisions/0006-json-canvas.md) |
| Canvases | `*.canvas` (JSON Canvas 1.0) plus optional `<name>.strokes.json` | [ADR 0006](decisions/0006-json-canvas.md) |
| `.sojunote/` | Disposable cache only. Never the only copy of anything. Folders that start with `.` are ignored when listing notes (this also skips Obsidian's `.obsidian/`). | [ADR 0004](decisions/0004-core-ui-split.md) |

**Line endings matter on Windows.** Python's text mode turns `\n` into `\r\n` when writing on
Windows, unless you pass `newline="\n"`. Verified on this machine: writing `'a\nb\n'` produced the
bytes `a\r\nb\r\n` by default and `a\nb\n` with `newline="\n"`. Reading in default text mode turns
`\r\n` back into `\n`. So `vault.py` should read in text mode (any line ending becomes `\n`) and
write with `newline="\n"`.

**Settings live outside the vault**, in the per-user config folder. On Windows the conventional
root is `%APPDATA%` (here `C:\Users\iphon\AppData\Roaming`), so for example
`%APPDATA%\sojunote\settings.json`. Because `core/settings.py` cannot use Qt's `QStandardPaths`, it
reads the environment variable itself. The exact folder name is decided in the settings work and is
**not yet final**. The log file goes in the same folder (see [section 7](#7-error-handling-policy)).

## 5. Data flows

These are the paths data takes for the five most common events. Each step names the layer that does it.

### 5.1 Open a note

1. **ui**: you pick a note in the quick switcher (Ctrl+O), the file panel, or by Ctrl+Click on a link.
2. **ui** calls **core** `vault.read(path)`, which returns the text as one `str`.
3. **ui** puts the text in the editor with `setPlainText`. This also resets the undo history, which
   is correct for a newly opened file.
4. **ui**: the highlighter styles the text. Qt runs it block by block (a **block** is one line in a
   plain-text editor).
5. **ui** starts the 300 ms outline/link timer (see 5.2). The outline and backlinks panels fill in
   when it fires.

Measured cost (PyQt5 / Qt 5.15.2, [qt.md](#sources)): loading a 20,000-line note into
`QPlainTextEdit` with a Markdown highlighter took 266–276 ms. The same note as rich text with
`setMarkdown` took about 3 s. This is the main reason for [ADR 0002](decisions/0002-plain-markdown-editor.md).
It must be re-measured on PySide6 in M4.

### 5.2 Type, then autosave

```
keystroke
  -> QPlainTextEdit changes one block
  -> highlighter re-styles that block (and the next ones only if their state changed, e.g. a code fence opened)
  -> document emits contentsChange(position, removed, added)
       -> restart parse timer (300 ms, single-shot)   -> on timeout: outline + links re-parse (5.3)
       -> restart save timer  (about 1 s, single-shot) -> on timeout: save
       -> mark tab "modified"
```

The **save** step:

1. **ui** gets the text: `editor.toPlainText()`. Measured at about 1.0 ms for a 20,000-line document.
2. **ui** calls **core** `vault.write(path, text)`.
3. **core** writes **atomically**: it writes to a temporary file in the same folder, calls
   `flush()` and `os.fsync()`, then swaps it into place with `os.replace()`. If anything fails, it
   deletes the temporary file and raises an error. The old file is never emptied first.
4. **core** returns the new file's modification time and size. **ui** remembers them, so the file
   watcher can recognise this change as "ours" (see 5.5).
5. **ui** clears the "modified" mark only after a successful write.
6. **ui** asks the background indexer to update the search index for this file (see 5.4).

A **debounce** is a timer that restarts on every event and only fires after a quiet period. It turns
"100 keystrokes" into "one save". `QTimer` (single-shot) restarted from `contentsChange` was verified
to work as a debounce: 8 keystrokes gave 0 rebuilds immediately and 1 rebuild after 400 ms idle
(qt.md, section 4).

Why atomic saves: `pad.py` opens the target with `open(path, "w")`, which empties the file
*before* the new content exists ([pad.py:1596](../pad.py#L1596), [pad.py:1056](../pad.py#L1056)).
A crash or an error while building the content leaves a 0-byte file. This was reproduced
(research finding *write-truncates-before-content*).

Two honest caveats, both from [tech.md](#sources):

- The Python docs promise `os.replace` is atomic only as "a POSIX requirement". On Windows it maps to
  `MoveFileExW(..., MOVEFILE_REPLACE_EXISTING)`, and the docs make **no atomicity promise**. Treat it
  as "atomic on POSIX, a safe swap in practice on the same NTFS drive".
- On this machine `os.replace` failed with `PermissionError [WinError 5]` while another handle had the
  target open. Sync tools (OneDrive), antivirus or another editor might do this. So the save should
  retry a few times with a short pause, and then report the failure.

Exact save delay (about 1 s), and whether to also save on focus loss, are set in the editor spec.
Ctrl+S saves immediately. Because autosave exists, closing a tab **flushes the pending save** instead
of asking "Discard changes?" (proposed; confirmed in the editor spec). `pad.py` shows why "Discard"
plus autosave is dangerous: a closed canvas tab's timer kept running and wrote the discarded change
anyway (finding *closed-tabs-never-deleted*). The new app stops a tab's timers and calls
`deleteLater()` on the widget when the tab closes.

### 5.3 Link index and outline update

1. **ui**: the 300 ms parse timer fires.
2. **ui** passes the editor's current text (from memory, not from disk) to **core**
   `markdown.parse(text)`, which returns headings, wikilinks and tags.
3. **ui** shows the headings in the outline panel.
4. **ui** calls **core** `link_index.update_note(path, links)`. The index removes the note's old
   outgoing links and adds the new ones. Backlinks of other notes change as a result.
5. **ui** refreshes the backlinks panel and, if open, the graph view.

The parser skips links and headings inside code fences and inline code; this was tested in
[tech.md](#sources) section 3. Measured costs: parsing a 22 KB note took about 1.3 ms; building
backlinks for 5,000 notes and about 20,000 links with plain `dict`s and `set`s took 8 ms; a full
heading rescan of 3,015 blocks took 3.9 ms. A 20,000-block rescan was not measured (a linear guess
is about 26 ms, **not verified**). So a full re-parse of the *current note* after the debounce is
fine to start with. Incremental parsing is an optional later optimisation.

At vault open, the link index for **all** notes is built in the background (section 6): from the
cache for files whose modification time and size are unchanged, and by re-parsing the rest.

### 5.4 Search index update

1. **ui**: after a successful save (not on every keystroke), send "re-index this path" to the
   background indexer.
2. **background thread**: **core** `search.index_note(path, text)` updates that note's row in the
   SQLite FTS5 table.
3. At vault open, the indexer compares each file's modification time and size with the cache and
   re-indexes only changed files. If `index.db` is missing or from an older format, it rebuilds it.

**SQLite FTS5** is SQLite's built-in full-text search. It is confirmed to work in this Python
(SQLite 3.50.4), including ranking with `bm25()`, `snippet()` for result previews, and the
`porter unicode61` tokenizer, which matches "connect" with "connected" ([tech.md](#sources),
section 4). Python's `sqlite3` only lets a connection be used in the thread that created it.
Verified here: using one from another thread raised `ProgrammingError: SQLite objects created in a
thread can only be used in that same thread`. So the indexer thread opens **its own** connection.

### 5.5 A file changes outside the app

Another editor, a sync tool, or the MCP server (M12) may change files while the app is open.

1. **ui**: a `QFileSystemWatcher` watches every folder in the vault and every open note.
2. On `directoryChanged`, rescan that folder's listing. The signal does not say which file changed.
3. On `fileChanged`, compare the file's modification time and size with what this app last wrote
   (5.2 step 4). If they match, it was our own save: ignore it.
4. If the changed file is open and **has no unsaved edits**: reload it, keeping the cursor near the
   same place. If it **has unsaved edits**: do not overwrite either side; show a bar offering "keep
   mine" or "load from disk". (Proposed behaviour; final wording in the vault navigation spec.)
5. Re-parse links (5.3) and re-index (5.4) for that file.

Verified on Windows in a normal temp folder ([qt.md](#sources) section 6), and the design rules that follow:

| Observation | Rule |
|-------------|------|
| Watching a folder is **not recursive**: a file created in a subfolder gave no signal | Add every vault folder, including new ones |
| `directoryChanged` carries no file name | Rescan the listing yourself |
| After a delete, the watch on that file is dropped and not restored if the file comes back | After any `fileChanged`, check the file exists and `addPath` it again |
| 20 rapid writes gave 9 `fileChanged` signals | Debounce the signals |
| An `os.replace` save kept the watch on this Windows machine | Atomic saves are compatible with watching |

**Not verified:** behaviour inside a OneDrive-synced folder, and mass renames by another program.

## 6. Threading model

A **thread** is a separate line of execution inside one program. Qt has a strict rule:

> "the GUI classes, notably QWidget and all its subclasses, are not reentrant. They can only be used
> from the main thread." — [Qt docs: Threads and QObjects](https://doc.qt.io/qt-6/threads-qobject.html)

So the plan is:

| Work | Where it runs | Status |
|------|---------------|--------|
| Editing, highlighting, painting, all widgets | UI (main) thread | Qt rule (cited above) |
| Outline and current-note link re-parse | UI thread, after a 300 ms debounce | Costs measured (5.3); small enough |
| Saving the current note | UI thread, synchronous | `toPlainText` measured at ~1 ms for 20k lines. The write + `fsync` time is **not measured yet**: measure in M4, move to a worker if it exceeds budget |
| File watching | UI thread (`QFileSystemWatcher` signals) | Behaviour verified on Windows (5.5) |
| Building the link index and search index for the whole vault; re-indexing saved notes | One background **indexer** thread (`QThread` with a worker object), which owns its own SQLite connection | **Planned**, not built |
| Graph layout above ~500 nodes | Background (`QThreadPool` + `QRunnable`, or a `QThread`) | **Planned**. Measured: pure-Python layout takes 31 ms per iteration at 500 nodes and 129 ms at 1,000 ([tech.md](#sources)) |

**How threads talk.** A worker never touches a widget. It **emits a signal** with plain data (for
example a list of search hits). Qt delivers a signal sent from another thread as a *queued*
connection: "The slot is invoked when control returns to the event loop of the receiver's thread"
([same Qt page](https://doc.qt.io/qt-6/threads-qobject.html)). So the UI receives the result safely
on the main thread.

**The GIL caveat.** Standard CPython 3.13 has a **GIL** (global interpreter lock): only one thread
runs Python code at a time, and it switches roughly every 5 ms. Verified here:
`sys.getswitchinterval()` is `0.005` and the GIL is enabled. A pure-Python background thread
therefore *shares* CPU time with the UI thread rather than running truly in parallel. A quick test
(PyQt5, offscreen) ran a 1.1 s CPU-bound loop in a `QThread` while a 10 ms UI timer kept ticking:
the median tick stayed at 10.0 ms and the worst was 22–26 ms, against 11–14 ms when idle. So a worker
keeps the UI responsive, but heavy work in both threads slows both down. If graph layout ever
competes with typing, the fallback options are a separate **process** or numpy. The same test has not
been run on PySide6 (**not verified**, expected to behave the same because the GIL is a Python
property, not a Qt one).

## 7. Error handling policy

Principle 4 in the [vision](01-vision.md): *never lose a word; errors are shown, never swallowed.*
`pad.py` breaks this in several verified ways: canvas autosave catches every exception with
`except Exception: pass` ([pad.py:1065](../pad.py#L1065)); `save_file` returns `True` even when the
write failed, so closing a tab after a failed save throws the work away ([pad.py:1567](../pad.py#L1567));
and `closeEvent` ignores the save result entirely ([pad.py:1823](../pad.py#L1823)).

The rules for the new app:

1. **Core raises; UI decides how to show it.** Core functions raise specific exceptions (for example
   a `VaultError` family: "note already exists", "invalid name", "could not write"). Core never shows
   a dialog and never prints.
2. **Catch only what you expect, where you can act on it.** Catch `OSError` around file operations,
   not `Exception`. Never write `except ...: pass`.
3. **Return values tell the truth.** A save function reports success only after the file is safely on
   disk. Callers (close tab, quit) check it and cancel the close if it failed.
4. **Show it in proportion:**

   | Situation | How it is shown |
   |-----------|-----------------|
   | Background problem the user can ignore for now (one file failed to index) | Status bar message + log |
   | Autosave failed | A status bar message that stays until a save succeeds, and the tab keeps its "modified" mark. Retries on the next change. |
   | User action failed (Ctrl+S, rename, create) | Dialog with the reason (the exception message) + log |
   | Closing or quitting with an unsaved note whose save failed | Dialog; the close is cancelled |

5. **Log everything.** Use Python's `logging` module with a rotating log file in the config folder
   (section 4). Log unexpected exceptions with `logging.exception(...)`, which records the traceback.
6. **A last-resort hook.** `ui/app.py` installs `sys.excepthook` so an unexpected exception is logged
   and shown in a dialog instead of killing the app. In `pad.py`, uncaught exceptions inside Qt
   callbacks terminated the process: Edit > Undo on a canvas tab ended it ([pad.py:1241](../pad.py#L1241),
   research finding *edit-actions-none-editor-crash*). PySide6's default behaviour for uncaught
   exceptions in slots has **not been verified**; the hook is needed either way.
7. **MCP server special case.** A stdio MCP server must never write to stdout: "Writing to stdout will
   corrupt the JSON-RPC messages and break your server" ([MCP docs](https://modelcontextprotocol.io/docs/develop/build-server)).
   It logs to the log file or stderr only.

## 8. Performance budgets

Principle 2: *work done on every keystroke must not grow with the size of the document.* These are
**targets**. The test document is 20,000 lines (about 374,000 characters), the size used in the
research benchmarks.

| Budget | Target | Evidence so far |
|--------|--------|-----------------|
| Keystroke handling | **< 16 ms** on a 20,000-line note (one frame at 60 Hz) | QPlainTextEdit + highlighter: median 0.18–0.22 ms, max 0.98 ms (PyQt5, qt.md §3) |
| Open a note | **< 500 ms** for 20,000 lines | 266–276 ms with highlighter (qt.md §3) |
| Per-keystroke work | **Nothing that walks the whole document** | `pad.py` re-walks every block 120 ms after any change: 78 ms at 20k lines, and the first pass after loading grows roughly with n² (finding *block-format-quadratic*) |
| Outline and link re-parse | **Debounced, ~300 ms idle** | Debounce verified; 3,015-block rescan 3.9 ms (qt.md §4) |
| Graph layout | **Off the UI thread above ~500 nodes** | Pure-Python layout: 31 ms/iteration at 500 nodes, 500 ms at 2,000 (tech.md §3) |
| Graph edges | **Drawn as one batched path item**, not one item per edge | 5,000 nodes / 15,000 edges: 3.4 s per render with one item per edge, 236–437 ms with one path (tech.md §3) |

How to check: time things with `time.perf_counter()` around the operation, and keep a small benchmark
script in `tests/` (or a `bench/` folder) that generates the 20,000-line note. Benchmarks must wait
for Qt's layout to finish before measuring, or the numbers are misleading (qt.md §3).

## 9. Testing strategy

| What | Tool | When |
|------|------|------|
| `core` (vault, parsing, links, search, layout, canvas model, settings) | **pytest**, plain functions, temporary folders (`tmp_path` fixture) | From M1/M2. Every core module has tests. |
| "core imports no Qt" | pytest, fresh subprocess (section 3) | M1/M2 |
| UI behaviour (keybinds change the text, outline click moves the cursor) | **pytest-qt** | From M4/M5, for the important paths only |
| Benchmarks against the budgets | small scripts using `time.perf_counter()` | M4 onwards, run by hand |

**pytest-qt supports PySide6.** Its PyPI page (version 4.5.0, released 2025-07-01) says it "Works with
either PySide6, PyQt6 or PyQt5", and you can force one with `qt_api=pyside6` in the pytest config.
The changelog for 4.5.0 says "Added official support for Python 3.13" and "Dropped support for EOL
PySide 2" ([PyPI](https://pypi.org/project/pytest-qt/),
[changelog](https://pytest-qt.readthedocs.io/en/latest/changelog.html)).

Known traps for UI tests, all verified in research:

- **Shortcuts only fire in the active window.** On the native Windows platform with a hidden test
  window, `QShortcut`s did not fire; tests must activate the window (qt.md §2).
- **The `offscreen` platform has no fonts on this machine.** Font-dependent results differ there
  (qt.md, top section). Run font-sensitive tests on the native platform with
  `Qt.WA_DontShowOnScreen`. Whether a Linux CI runner's offscreen platform has fonts is not verified.
- **Benchmarks must wait for layout** (section 8).

**CI** (continuous integration, the GitHub workflow that runs on every push) today runs Python
3.9–3.11 without PyQt and with no tests, so pytest has nothing to collect. Per pytest's documented
exit codes that is exit code 5, which fails the step (not run locally). M1 fixes this: run the core
tests without Qt, on Python versions PySide6 supports. PySide6 needs Python 3.10 or newer
([ADR 0003](decisions/0003-pyside6.md)), so 3.9 must leave the matrix.

## 10. Migration plan from pad.py

**`pad.py` stays the daily driver until the new app reaches parity at M11.** Then it is retired.
Until then:

- **M0** fixes a few high-value bugs in `pad.py` so it is pleasant to use meanwhile (for example the
  drawing crash at [pad.py:769](../pad.py#L769) and the duplicate shortcuts).
- No new features are added to `pad.py`. New work goes into the `sojunote` package.
- Both apps can be used side by side. The new app works on the vault; `pad.py` keeps working on its
  own `.html`/`.txt`/`.canvas` files.

What happens to each part of `pad.py`:

| `pad.py` part | Fate | Why |
|---------------|------|-----|
| Palette constants ([pad.py:41](../pad.py#L41)) and stylesheet | **Ported** into `ui/theme.py`, with every repeated literal given a name | Same look; one place to change it |
| Per-language code colouring rules (`SYNTAX_RULES`, [pad.py:81](../pad.py#L81)) | **Ported** into `ui/highlighter.py`, fixing the rule-order bug | The rules are good data |
| Bracket auto-pairing ([pad.py:340](../pad.py#L340)) | **Ported**, without auto-pairing quotes in prose (`don't` gets a stray `'` today) | Useful, small |
| Line-number gutter ([pad.py:503](../pad.py#L503)) | **Rewritten**: paint only visible lines (today it walks from the first line on every repaint) | Performance |
| Rich-text editor `PadEditor(QTextEdit)` ([pad.py:287](../pad.py#L287)) | **Rewritten** on `QPlainTextEdit` | [ADR 0002](decisions/0002-plain-markdown-editor.md) |
| Headings as font sizes ([pad.py:1771](../pad.py#L1771)) | **Rewritten** as line-based `#` headings with Ctrl+0..6 | Today they only style characters and are not real headings |
| Save/load ([pad.py:1594](../pad.py#L1594)) | **Rewritten** in `core/vault.py`: atomic, honest return values | Data-loss findings |
| Find & replace on HTML source ([pad.py:603](../pad.py#L603)) | **Rewritten** to work on text | Today "Replace All" can hit HTML tags |
| Canvas items and undo commands ([pad.py:624](../pad.py#L624)–[937](../pad.py#L937)) | **Concepts ported, code rewritten** in `ui/canvas_view.py` + `core/canvas_model.py` | New file format ([ADR 0006](decisions/0006-json-canvas.md)) |
| Shortcuts scattered over menus and toolbar | **Rewritten** as one registry, `ui/keymap.py` | Ambiguous-shortcut bug |
| Collab tab and auto-started Node server ([pad.py:1086](../pad.py#L1086), [1477](../pad.py#L1477)) | **Not ported.** Stays in `pad.py`; real-time collab is revisited in M14 | Non-goal for now ([vision](01-vision.md)) |
| Underline, text colours, highlight colours, font family, inline base64 images, rich tables | **Dropped or changed** | No Markdown form; see the table in [ADR 0002](decisions/0002-plain-markdown-editor.md) |

**Bringing old files in:**

- **Legacy `.html` notes → Markdown** (M7, "import legacy notes"). This conversion needs Qt to read
  Qt's HTML, so it lives in `ui/` or a one-off tool, not in `core`. `pad.py` headings are styled
  spans, not `<h1>`, so `toMarkdown()` alone will not produce `#` headings; the importer must map font
  sizes 22/17/13 pt to `#`/`##`/`###`. `toMarkdown()` in Qt 5.15.2 also has known losses (qt.md §1).
  The exact method is designed in the M7 spec and is **not yet verified**.
- **Legacy `.canvas` → JSON Canvas** (M11). Mapping in [ADR 0006](decisions/0006-json-canvas.md).
  Card bodies are Qt HTML today, so they need the same HTML→Markdown step.
- Old files are never modified in place; the importer writes new files into the vault.

## 11. Open questions

These are known unknowns, to settle in the milestone named.

| Question | Settle in |
|----------|-----------|
| Exact autosave delay; also save on focus loss? | M4 editor spec |
| Exact settings folder name and file layout | M4 |
| Write + `fsync` time for a 374 KB note on this disk (does saving fit the keystroke budget?) | M4 |
| Does `index.db` inside a OneDrive-synced vault cause sync conflicts? The cache is disposable, so this is recoverable, but it may be better kept in the local app-data folder. Not verified. | M9 |
| Two processes (app + MCP server) updating `index.db`. SQLite allows many readers but "only one process can be making changes to the database at any moment" ([SQLite FAQ](https://www.sqlite.org/faq.html#q5)), using locks. Who writes the cache, and is WAL mode needed? | M12 |
| PySide6 behaviour for uncaught exceptions in slots | M4 |

## Sources

- Research notes for these docs (in the session scratchpad, not in the repo): `arch.md` (map of
  `pad.py`), `findings.md` (verified bugs), `qt.md` (Qt API checks and benchmarks), `tech.md` (links,
  JSON Canvas, graph, SQLite, MCP, atomic writes). Benchmarks ran on this machine: Python 3.13.14,
  PyQt5 5.15.11, Qt 5.15.2.
- Checks run while writing this page: Windows newline behaviour, `sqlite3` thread rule, GIL timer test.
- [Qt: Threads and QObjects](https://doc.qt.io/qt-6/threads-qobject.html) ·
  [QPlainTextEdit](https://doc.qt.io/qt-6/qplaintextedit.html) ·
  [Python os.replace](https://docs.python.org/3/library/os.html#os.replace) ·
  [SQLite FTS5](https://www.sqlite.org/fts5.html) ·
  [pytest-qt](https://pytest-qt.readthedocs.io/)
