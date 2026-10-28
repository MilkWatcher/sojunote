# Roadmap

This page lists the order in which sojunote gets built. The work is split into **milestones**: small
chunks of work that each end with something that works. Each milestone takes roughly 1–3 weeks of
part-time work. The estimates below are guesses, not measurements. If a milestone runs past three
weeks, split it at one of the stage boundaries given in its section.

Each milestone also teaches something. The [curriculum](06-curriculum.md) has a matching section for
every milestone: the concepts it introduces, a practice exercise, and how to tell you're ready to
move on. Terms are defined in the [glossary](glossary.md). Every key mentioned here comes from
[keybindings.md](keybindings.md).

**You write the code.** These pages say *what* to build and *how you'll know it works*. They never
contain the finished solution.

## Contents

- [Overview](#overview)
- [How the milestones depend on each other](#how-the-milestones-depend-on-each-other)
- [Definition of done (every milestone)](#definition-of-done-every-milestone)
- Milestones: [M0](#m0-warm-up) · [M1](#m1-foundations) · [M2](#m2-vault-core) ·
  [M3](#m3-markdown-parsing-core) · [M4](#m4-new-editor-shell) · [M5](#m5-keyboard-first-editing) ·
  [M6](#m6-outline-sidebar) · [M7](#m7-vault-navigation) · [M8](#m8-links-and-backlinks) ·
  [M9](#m9-vault-search) · [M10](#m10-graph-view) · [M11](#m11-canvas-v2) ·
  [The parity point](#the-parity-point-retiring-padpy) · [M12](#m12-ai-second-brain) ·
  [M13](#m13-fullstack-i) · [M14](#m14-fullstack-ii)

## Overview

| ID | Milestone | Goal | Main deliverable | Specs | Est. effort |
|----|-----------|------|------------------|-------|-------------|
| M0 | Warm-up | Make the daily driver stop crashing; build confidence | Five `pad.py` bugs fixed | [known-issues](known-issues.md) | 1 week |
| M1 | Foundations | A professional project setup | venv, `pyproject.toml`, package skeleton, pytest, flake8, green CI | [architecture §2, §9](03-architecture.md#2-package-layout) | 1–2 weeks |
| M2 | Vault core | Read and write notes safely | `core/vault.py` + tests | [vault-and-files](features/vault-and-files.md) | 2 weeks |
| M3 | Markdown parsing core | Understand a note's structure | `core/markdown.py` + tests | [editor](features/editor.md), [outline-sidebar](features/outline-sidebar.md), [links](features/links-and-backlinks.md) | 2 weeks |
| M4 | New editor shell | The first window of the new app | PySide6 window, tabs, plain-text editor, highlighter, autosave | [editor](features/editor.md), [vault-and-files](features/vault-and-files.md) | 2–3 weeks |
| M5 | Keyboard-first editing | Structure a note without the mouse | `ui/keymap.py`, heading and formatting commands | [keybindings](keybindings.md), [editor](features/editor.md) | 2 weeks |
| M6 | Outline sidebar | See and jump through a note's headings | `ui/outline_panel.py` | [outline-sidebar](features/outline-sidebar.md) | 1–2 weeks |
| M7 | Vault navigation | Move around many notes | File panel, quick switcher, command palette, file watching, legacy import | [vault-and-files](features/vault-and-files.md) | 3 weeks (split M7a/M7b if needed) |
| M8 | Links and backlinks | Connect notes | `core/links.py`, Ctrl+Click, backlinks panel | [links](features/links-and-backlinks.md) | 2 weeks |
| M9 | Vault search | Find anything | `core/search.py` (SQLite FTS5), search panel | [search](features/search.md) | 2 weeks |
| M10 | Graph view | See the shape of your notes | `core/graph_layout.py`, `ui/graph_view.py` | [graph-view](features/graph-view.md) | 2–3 weeks |
| M11 | Canvas v2 | Boards in the new app; reach parity | `core/canvas_model.py`, `ui/canvas_view.py`, legacy converter | [canvas](features/canvas.md) | 3 weeks per stage group (split M11a/M11b if needed) |
| — | **Parity point** | Retire `pad.py` | Checklist below | — | — |
| M12 | AI second brain | Let Claude read and search your notes | `ai/mcp_server.py` | [ai-second-brain](features/ai-second-brain.md) | 2 weeks |
| M13 | Fullstack I | The vault over HTTP, read in a browser | FastAPI app + small TypeScript web client | Spec written at the start of M13 | 3 weeks |
| M14 | Fullstack II | Real users, real server | Auth, Postgres, Docker, HTTPS, collab revisited | [collaboration](features/collaboration.md); more written at the start of M14 | 3+ weeks (split M14a/M14b) |

## How the milestones depend on each other

An arrow means "must be finished first". M2 and M3 don't depend on each other, so either can come
first.

```mermaid
flowchart LR
  M0 --> M1
  M1 --> M2
  M1 --> M3
  M2 --> M4
  M3 --> M5
  M4 --> M5
  M3 --> M6
  M4 --> M6
  M2 --> M7
  M4 --> M7
  M3 --> M8
  M7 --> M8
  M7 --> M9
  M3 --> M9
  M8 --> M10
  M7 --> M11
  M11 --> P[Parity: retire pad.py]
  M8 --> M12
  M9 --> M12
  M9 --> M13
  M8 --> M13
  M13 --> M14
```

M12 (AI) does not need the parity point, and neither does M10 (graph). If you'd rather do AI before
canvas, that order works too. Record the change here when you make it.

## Definition of done (every milestone)

A milestone is done only when **all** of these are true. Each milestone section below adds its own
items.

1. **It works.** Every acceptance criterion linked in the milestone section passes when you try it by
   hand.
2. **Tests pass.** `python -m pytest` exits with code 0. New `core` code has tests. See
   [development.md](development.md#run-the-tests).
3. **Lint is clean.** flake8 reports nothing with the project settings. See
   [development.md](development.md#lint-with-flake8).
4. **Docs are updated in the same branch.** If the code now behaves differently from a doc, the doc
   changes. That includes ticking the checkboxes in this file.
5. **You can explain every line.** For each changed file you can say what each line does and why it
   is there. If you can't, that part isn't finished yet. Ask for a review (the `professor` skill)
   and keep going until you can.
6. **It's merged.** The milestone branch is merged into `main`, and CI is green on `main`. See
   [development.md](development.md#git-workflow).

---

## M0 Warm-up

**Goal.** Fix five small, high-value bugs in `pad.py`, the app you use every day.

**Why now.** You get quick wins in code you already know. Two of these bugs end the app without a
save prompt, so fixing them protects your notes until the new app replaces `pad.py`. Each fix is a
few lines and teaches one idea.

**Deliverables.** Do them in this order. The fourth builds on the second.

- [ ] [`stroke-setbrush-crash`](known-issues.md#stroke-setbrush-crash) (starter):
  `CanvasStroke` calls `setBrush(Qt.NoBrush)` at [pad.py:769](../pad.py#L769). That raises
  `TypeError`, so the first mouse press with the Draw tool closes the whole app, and a canvas file
  that contains a stroke fails to load.
- [ ] [`edit-actions-none-editor-crash`](known-issues.md#edit-actions-none-editor-crash) (starter):
  the Edit menu's Undo, Redo, Cut, Copy, Paste and Select All ([pad.py:1241](../pad.py#L1241)) and
  Print ([pad.py:1610](../pad.py#L1610)) call a method on `current_editor()`. On a Canvas or Collab
  tab that is `None`, so the app ends with an `AttributeError`.
- [ ] [`duplicate-format-shortcuts`](known-issues.md#duplicate-format-shortcuts) (starter):
  Ctrl+B, Ctrl+I, Ctrl+U, Ctrl+K and Ctrl+Shift+K are each bound to two separate actions, one in the
  menu ([pad.py:1270](../pad.py#L1270)) and one on the toolbar ([pad.py:1362](../pad.py#L1362)). Qt
  calls this ambiguous and runs neither while the toolbar is visible.
- [ ] [`canvas-undo-shortcut-ambiguous`](known-issues.md#canvas-undo-shortcut-ambiguous)
  (intermediate): Ctrl+Z belongs to both the canvas's own shortcut
  ([pad.py:812](../pad.py#L812)) and the window's Edit > Undo ([pad.py:1241](../pad.py#L1241)), so
  pressing it on a focused canvas does nothing.
- [ ] [`tab-width-wrong`](known-issues.md#tab-width-wrong) (intermediate): the comment says a tab is
  4 spaces wide, but the code multiplies by 5, and it measures the font before the stylesheet has
  set Consolas ([pad.py:301](../pad.py#L301)). On Windows a Tab ends up 15 px wide, less than half of
  four spaces (32 px). Changing 5 to 4 alone makes it *smaller*. The font timing is the real cause.
- [ ] Optional: point `pad.spec` at the repo's `pad.py` so the exe you build contains these fixes.
  Today it builds a second copy of the repo in `C:\Users\iphon\.local\bin`. See
  [development.md](development.md#build-the-exe).

**Acceptance.** For each issue, follow the "What happens" steps in its
[known-issues](known-issues.md) entry. The bug no longer happens, and nothing else you try in the
same area breaks.

**Depends on.** Nothing. Run `pad.py` from a virtual environment
([development.md](development.md#set-up-the-environment)).

**Concepts.** Reading tracebacks, `None` checks, one object used in several places, initialisation
order. See [curriculum M0](06-curriculum.md#m0-warm-up).

**Done when** (in addition to the [shared definition](#definition-of-done-every-milestone)):

- One commit per bug, each message naming the issue id.
- `pad.py` keeps its own keys. Don't move it to the new keymap; it is retired at the parity point.
- Each issue's **Status** in [known-issues.md](known-issues.md) says it is fixed, with the commit.

---

## M1 Foundations

**Goal.** Set up the project the way professional Python projects are set up, so every later
milestone can be tested automatically.

**Why now.** Every later milestone adds tests. CI (continuous integration: GitHub runs your checks on
every push) is broken today. It tests Python 3.9–3.11 without PyQt5, and with no tests to collect,
pytest exits with code 5, which fails the step. Code written after this point lands on a project
that checks itself.

**Deliverables.**

- [ ] A virtual environment at `.venv`, made with the command in
  [development.md](development.md#set-up-the-environment). `.gitignore` gains `.venv/`,
  `.pytest_cache/` and `*.egg-info/`.
- [ ] `pyproject.toml`: project name, version, `requires-python`, and dependency groups as proposed in
  the [architecture](03-architecture.md#2-package-layout). `core` uses only the standard library.
  Optional extras: `ui` (PySide6-Essentials, pinned to a minor range per
  [ADR 0003](decisions/0003-pyside6.md)), `ai` (later), `dev` (pytest, pytest-qt, flake8).
- [ ] The package skeleton: `sojunote/__init__.py`, `sojunote/__main__.py`,
  `sojunote/core/__init__.py`, `sojunote/ui/__init__.py`. `python -m sojunote` opens an empty
  PySide6 window titled "sojunote".
- [ ] `tests/` with the first tests: one trivial test that proves pytest runs, and the "core imports
  no Qt" test described in the [architecture](03-architecture.md#3-the-dependency-rule).
- [ ] A flake8 config file (`.flake8`, `setup.cfg` or `tox.ini`; flake8 does not read
  `pyproject.toml`) with `exclude = .venv,build,dist` and the same `max-line-length` as CI.
- [ ] CI fixed: the Python versions match `requires-python` (PySide6 needs 3.10 or newer), the
  project installs with its `dev` extra (no Qt, so CI stays fast), and flake8 and pytest both pass.
- [ ] A `.gitattributes` file so Markdown and Python files keep `\n` line endings on checkout (see
  [development.md](development.md#line-endings)).
- [ ] The git workflow used for real: M1 itself is built on a branch and merged with a pull request.

**Acceptance.**

- `python -m sojunote` opens a window. Closing it exits cleanly.
- `python -m pytest` collects at least two tests and exits with code 0.
- `python -m flake8` exits with code 0 and doesn't scan `.venv`.
- The CI run for the merge commit on GitHub is green.
- A fresh clone, set up by following [development.md](development.md) word for word, reaches the
  same state. That proves the doc is right.

**Depends on.** Nothing. You can start it in parallel with M0.

**Concepts.** Virtual environments, packages and modules, `__main__`, `pyproject.toml`, pytest
basics, linting, CI, git branches. See [curriculum M1](06-curriculum.md#m1-foundations).

**Done when:** [development.md](development.md) describes the real setup, with the `pip install`
line updated to install from `pyproject.toml`.

---

## M2 Vault core

**Goal.** A `Vault` class that lists, reads and writes notes safely, in pure Python.

**Why now.** Every feature reads or writes notes. Doing it once, carefully, fixes several of
`pad.py`'s data-loss problems for good: writes that truncate the file before the new content is ready
([`write-truncates-before-content`](known-issues.md#write-truncates-before-content)), saves that
report success after failing
([`save-returns-true-on-failure`](known-issues.md#save-returns-true-on-failure)), and errors that
are silently swallowed ([`autosave-silent-except`](known-issues.md#autosave-silent-except)).

**Deliverables.**

- [ ] `sojunote/core/vault.py`: open a vault folder, list notes, read a note, write a note.
- [ ] Atomic save: write to a temporary file in the same folder, flush, `fsync`, then `os.replace`
  onto the target. The [vault spec](features/vault-and-files.md) has the details, including the
  Windows retry on `PermissionError`.
- [ ] Naming rules for note files, as the spec defines them.
- [ ] Errors are raised as your own exception types with clear messages, never swallowed.
- [ ] Notes are read and written as UTF-8 with `\n` line endings.
- [ ] Tests for every public method, using pytest's `tmp_path` fixture (a fresh temporary folder per
  test).

**Acceptance.** The M2 items in the
[vault-and-files acceptance criteria](features/vault-and-files.md#acceptance-criteria).

**Depends on.** M1.

**Concepts.** `pathlib`, file encodings, context managers, exceptions, classes, dataclasses, type
hints, atomic writes. See [curriculum M2](06-curriculum.md#m2-vault-core).

**Done when:** `core/vault.py` has no Qt import (the M1 test proves it), and a test shows that a
failed write leaves the old file untouched.

---

## M3 Markdown parsing core

**Goal.** Pure functions that read one note's text and return its structure: headings (as an outline
tree), code fences, `[[wikilinks]]`, `#tags` and frontmatter.

**Why now.** The outline (M6), links (M8), search (M9), graph (M10) and AI (M12) all need it. It is
pure string work, so it is the best place to learn regular expressions and test-driven development
before any UI exists.

**Deliverables.**

- [ ] `sojunote/core/markdown.py` with functions for headings, fence detection, wikilinks, tags and
  frontmatter.
- [ ] A fence-aware scan: links, tags and headings inside fenced code are ignored, and so are
  links and tags inside inline code.
- [ ] Headings turned into a tree (an H3 under the H2 above it).
- [ ] Heading-line helpers that M5 needs, such as "what level is this line?" and "this line at
  level n".
- [ ] Parametrised tests for every case listed in the specs, including the tricky ones: `#1984` is
  not a tag, `# Heading` is not a tag, and `[[x]]` inside a code fence is not a link.

**Acceptance.** The parsing items in the acceptance criteria of [outline-sidebar](features/outline-sidebar.md) and
[links-and-backlinks](features/links-and-backlinks.md). The tested patterns those specs point to are
the starting point, but you write and test them yourself.

**Depends on.** M1.

**Concepts.** String methods, the `re` module, state machines, trees and recursion, comprehensions,
test-driven development with `pytest.mark.parametrize`. See
[curriculum M3](06-curriculum.md#m3-markdown-parsing-core).

**Done when:** parsing a 20,000-line note takes well under the 300 ms debounce. Measure it with
`time.perf_counter()` and write the number in the spec.

---

## M4 New editor shell

**Goal.** The first window of the new app: tabs, a `QPlainTextEdit` editor, the theme, the Markdown
highlighter, and opening, saving and autosaving vault notes.

**Why now.** M2 can store notes and M3 can understand them. This is where you first see the new app
and can start comparing it with `pad.py`. It follows [ADR 0002](decisions/0002-plain-markdown-editor.md)
(Markdown text is the source of truth) and [ADR 0003](decisions/0003-pyside6.md) (PySide6).

**Deliverables.**

- [ ] `ui/app.py` and `ui/main_window.py`: application start-up, an error hook that shows errors
  instead of the app just disappearing, the main window and tabs.
- [ ] `ui/theme.py`: every colour, font and the stylesheet in one place.
- [ ] `ui/editor.py`: a `QPlainTextEdit` subclass that loads text through `Vault` and saves through
  `Vault`.
- [ ] `ui/highlighter.py`: a `QSyntaxHighlighter` that styles headings, bold, italic, inline code,
  fenced code, `[[links]]` and `==highlights==`, one block at a time.
- [ ] Autosave after a short idle delay (the delay is set in the [editor spec](features/editor.md)),
  plus Ctrl+S to save at once. Save failures are shown to you.
- [ ] Tab keys: Ctrl+W closes a tab (saving first), Ctrl+Tab and Ctrl+Shift+Tab move between tabs,
  Ctrl+Q quits.
- [ ] Zoom: Ctrl+= and Ctrl+- zoom in and out. Reset zoom is in the View menu only, because Ctrl+0
  belongs to headings.
- [ ] Choosing a vault on first run. The setting is stored in `core/settings.py`, outside the vault.
- [ ] A benchmark script that opens a generated 20,000-line note and times opening and typing.

**Acceptance.** The M4 items in the [editor](features/editor.md#acceptance-criteria) and
[vault-and-files](features/vault-and-files.md#acceptance-criteria) acceptance criteria, and the
[performance budgets](03-architecture.md#8-performance-budgets): opening a 20,000-line note under
500 ms, and keystroke handling under 16 ms.

**Depends on.** M2 (and M1). M3 helps the highlighter but isn't required.

**Concepts.** Inheritance and `super()`, the event loop, signals and slots, the lambda late-binding
trap, debouncing with timers. See [curriculum M4](06-curriculum.md#m4-new-editor-shell).

**Done when:** you have written one real note in the new app and opened the file in another editor,
and it is exactly what you typed.

---

## M5 Keyboard-first editing

**Goal.** Structure a note without touching the mouse.

**Why now.** This is the first pillar of the [vision](01-vision.md). The shell from M4 exists, and
M3 has the heading-line helpers.

**Deliverables.**

- [ ] `ui/keymap.py`: one registry that binds each key once and refuses a duplicate. This makes
  `pad.py`'s ambiguous-shortcut bug impossible.
- [ ] Headings: Ctrl+1 to Ctrl+6 set the current line or lines to that level, and pressing the same
  level again returns them to body text. Ctrl+0 makes body text. Alt+Shift+Right and Alt+Shift+Left
  demote and promote by one level.
- [ ] Inline formatting: Ctrl+B bold (`**`), Ctrl+I italic (`*`), Ctrl+Shift+H highlight (`==`),
  Ctrl+E inline code. Each wraps the selection, or the word at the cursor, as the spec says.
- [ ] Ctrl+Shift+K code block, Ctrl+K insert `[[link]]`, Ctrl+Enter toggle the task checkbox
  `- [ ]` / `- [x]`.
- [ ] Each command is a single undo step.
- [ ] Ctrl+F find in note and Ctrl+H find and replace, working on the text (not on HTML, which was
  `pad.py`'s [`replace-all-on-html`](known-issues.md#replace-all-on-html) bug).
- [ ] Ctrl+L toggles line numbers, painting only the visible lines.
- [ ] pytest-qt tests for the heading keys and at least two formatting keys.

**Acceptance.** Every key in [keybindings.md](keybindings.md) that belongs to M5 does what it says,
and the M5 items in the [editor acceptance criteria](features/editor.md#acceptance-criteria) pass.

**Depends on.** M4, M3.

**Concepts.** Dictionaries as registries, the command idea, `QTextCursor` edit blocks, testing UI
with pytest-qt. See [curriculum M5](06-curriculum.md#m5-keyboard-first-editing).

**Done when:** the keymap test fails if the same key is registered twice.

---

## M6 Outline sidebar

**Goal.** A collapsible panel that shows the current note's headings as a tree, updates as you type,
and jumps to a heading when you click it.

**Why now.** M3 builds the heading tree, and M4 gives you the editor and the timer pattern.

**Deliverables.**

- [ ] `ui/outline_panel.py` with a tree of headings. Ctrl+Shift+O toggles it.
- [ ] Refresh debounced to about 300 ms after you stop typing. No work per keystroke that walks the
  whole document.
- [ ] Clicking a heading moves the cursor there and scrolls it into view.
- [ ] The current heading is highlighted as the cursor moves (if the spec asks for it).
- [ ] Stretch: folding a section (hiding the lines under a heading).

**Acceptance.** [Outline acceptance criteria](features/outline-sidebar.md#acceptance-criteria).

**Depends on.** M3, M4.

**Concepts.** Tree widgets, mapping data to a view, debouncing, and keeping indexes valid while the
text changes. See [curriculum M6](06-curriculum.md#m6-outline-sidebar).

**Done when:** on the 20,000-line benchmark note, typing stays under the 16 ms budget with the
outline open.

---

## M7 Vault navigation

**Goal.** Move around many notes quickly, and bring your old `pad.py` notes in.

**Why now.** Until now the app works with one note at a time. Links (M8) and search (M9) need the
whole vault.

**Stages.** If M7 runs past three weeks, split it as the
[vault spec](features/vault-and-files.md) suggests: **M7a** is the first three items below, and
**M7b** is the rest.

**Deliverables.**

- [ ] `ui/file_panel.py`: the vault's notes in a panel. Ctrl+Shift+E toggles it.
- [ ] `ui/quick_switcher.py`: Ctrl+O, type part of a name, Enter opens the note.
- [ ] Create, rename and delete notes (deleted notes go to the Recycle Bin, per the spec). Ctrl+N
  makes a new note.
- [ ] `ui/command_palette.py`: Ctrl+P runs any command by name, including commands with no key.
- [ ] External-change watching: a note changed by another program is reloaded, and unsaved edits are
  never silently overwritten.
- [ ] Import legacy `.html` notes from `pad.py` into the vault as Markdown, with a report of what
  formatting couldn't be carried across.

**Acceptance.** The M7 items in the
[vault-and-files acceptance criteria](features/vault-and-files.md#acceptance-criteria).

**Depends on.** M2, M4.

**Concepts.** Fuzzy matching, the command registry, file-system events, debouncing again, and
conflict handling. See [curriculum M7](06-curriculum.md#m7-vault-navigation).

**Done when:** all your real `pad.py` notes are imported and open correctly in the new app.

---

## M8 Links and backlinks

**Goal.** `[[Note name]]` links that work: Ctrl+Click follows them, unknown targets can be created,
and a backlinks panel shows what links to the current note.

**Why now.** This is the third pillar ("Connect"). It needs M3's wikilink parser and M7's view of
the whole vault.

**Deliverables.**

- [ ] `core/links.py`: a `LinkIndex` holding outgoing links and backlinks for every note, resolving
  `[[names]]` by the rule in the spec, and listing unresolved links.
- [ ] Incremental updates: saving one note re-parses that note only.
- [ ] Ctrl+Click on a `[[link]]` opens the note, or offers to create it.
- [ ] `ui/backlinks_panel.py`. Ctrl+Shift+B toggles it.
- [ ] Stretch: renaming a note updates the links that point to it.

**Acceptance.** [Links and backlinks acceptance criteria](features/links-and-backlinks.md#acceptance-criteria).

**Depends on.** M3, M7.

**Concepts.** Graphs as dictionaries of sets, Big-O, and keeping two views of the same data in
sync. See [curriculum M8](06-curriculum.md#m8-links-and-backlinks).

**Done when:** building the index for a generated 5,000-note vault is timed, and the number is in
the spec.

---

## M9 Vault search

**Goal.** Full-text search across the whole vault, with snippets, from Ctrl+Shift+F.

**Why now.** With more than a handful of notes, finding things is the main problem. The same index
powers the AI in M12.

**Deliverables.**

- [ ] `core/search.py`: an SQLite FTS5 index at `<vault>/.sojunote/index.db`. It is a disposable
  cache ([ADR 0004](decisions/0004-core-ui-split.md)): deleting it is always safe, and it is rebuilt
  from the files.
- [ ] Incremental re-indexing: only notes that changed since the last run are indexed again.
- [ ] `ui/search_panel.py` with ranked results and highlighted snippets. Clicking a result opens the
  note at the match.
- [ ] Tests: index, search, update, delete, and rebuild after the database file is deleted.

**Acceptance.** [Search acceptance criteria](features/search.md#acceptance-criteria).

**Depends on.** M3, M7.

**Concepts.** SQL, the `sqlite3` module, parameterised queries, transactions, full-text indexes.
See [curriculum M9](06-curriculum.md#m9-vault-search).

**Done when:** deleting `.sojunote/` and restarting the app gives the same search results.

---

## M10 Graph view

**Goal.** A picture of all your notes and the links between them. Ctrl+G opens it.

**Why now.** M8's `LinkIndex` already holds the graph. M10 lays it out and draws it.

**Stages.** The [graph-view spec](features/graph-view.md#milestones) builds this in five stages.
Stages 1–3 are the core. Stages 4–5 can move to a later week.

**Deliverables.**

- [ ] `core/graph_layout.py`: a force-directed layout in pure Python, with tests.
- [ ] `ui/graph_view.py`: nodes as items, all edges drawn as **one** batched path item, pan and zoom,
  click to open a note.
- [ ] Layout runs off the UI thread above about 500 nodes.
- [ ] Stretch: a local graph (only the neighbours of the current note).

**Acceptance.** [Graph view acceptance criteria](features/graph-view.md#acceptance-criteria) and the
graph [performance budgets](03-architecture.md#8-performance-budgets).

**Depends on.** M8 (and M4).

**Concepts.** Vectors and simple physics, profiling with `time.perf_counter` and `cProfile`,
threads. See [curriculum M10](06-curriculum.md#m10-graph-view).

**Done when:** a 2,000-node generated vault shows a graph without freezing the window.

---

## M11 Canvas v2

**Goal.** Canvas pages in the new app, stored as JSON Canvas 1.0
([ADR 0006](decisions/0006-json-canvas.md)): text, file, link and group nodes, edges, freehand
strokes in a sidecar file, undo, and a converter for `pad.py` canvases.

**Why now.** It is the last feature `pad.py` has that the new app lacks. When it is done, the new app
reaches parity.

**Stages.** This is the biggest milestone. The [canvas spec](features/canvas.md#milestones) splits it
into stages. Stop after any stage with something working. If it runs past three weeks, call the
first half **M11a** and the rest **M11b**.

**Deliverables.**

- [ ] `core/canvas_model.py`: load and save JSON Canvas, plus the `<name>.strokes.json` sidecar, with
  round-trip tests (save, then load, gives the same data, nodes in ascending z-order).
- [ ] `ui/canvas_view.py`: cards, images as file nodes (copied into `attachments/`), links, groups,
  edges, freehand drawing.
- [ ] Undo and redo with undo commands. Ctrl+Z and Ctrl+Shift+Z are handled by the canvas only while
  it has focus (no duplicate global binding). Delete removes selected items only when no card text
  is being edited.
- [ ] Ctrl+Shift+N creates a new canvas.
- [ ] Legacy converter: `pad.py` `.canvas` files become JSON Canvas files in the vault.
- [ ] Canvas autosave uses the vault's atomic save.

**Acceptance.** [Canvas acceptance criteria](features/canvas.md#acceptance-criteria).

**Depends on.** M7 (and M2, M4). M8 is used for opening note cards by name.

**Concepts.** JSON and serialisation, schemas, the Command pattern, coordinate systems. See
[curriculum M11](06-curriculum.md#m11-canvas-v2).

**Done when:** every real `pad.py` canvas you have is converted and opens correctly.

---

## The parity point: retiring pad.py

After M11, the new app does everything you use `pad.py` for. Retire `pad.py` when every box is
ticked:

- [ ] All legacy `.html` notes are imported (M7) and all legacy `.canvas` files are converted (M11).
- [ ] You have used only the new app for two weeks of normal work, and every problem you found is
  fixed or written down.
- [ ] Find and replace, line numbers and code-block highlighting work in the new app. These were
  `pad.py` features.
- [ ] The new app can be built into an exe (or you have decided you don't need one), and
  [development.md](development.md) explains how.
- [ ] Decide what happens to the Collab tab. It is not ported
  ([architecture §10](03-architecture.md#10-migration-plan-from-padpy)). Until M14 you can open
  collab-poc in a browser instead. **This is your decision.**
- [ ] `pad.py` and `pad.spec` are removed from `main` in one commit whose message says why. Git
  history keeps them, so nothing is lost.
- [ ] [current-state](02-current-state.md), [known-issues](known-issues.md) and the
  [docs index](README.md) are updated to say `pad.py` is retired.

---

## M12 AI second brain

**Goal.** Claude Code and Claude Desktop can search, read and add to your notes through an MCP
server, and only with your permission.

**Why now.** The fourth pillar ("Think"). The tools are thin wrappers over things that already exist:
the vault (M2), parsing (M3), links (M8) and search (M9). See
[ADR 0005](decisions/0005-ai-via-mcp.md).

**Deliverables.**

- [ ] `ai/mcp_server.py` using the `mcp` package version 2. The class is `MCPServer`
  (`from mcp.server import MCPServer`). Tutorials that import `FastMCP` describe version 1.
- [ ] Tools as listed in the spec: search, read, backlinks, create, append.
- [ ] The permission model from the spec: writes only add, never destroy, and every path is checked
  so that nothing outside the vault can be read or written.
- [ ] Registered with Claude Code and with Claude Desktop, with the steps written down.
- [ ] Tests that call the tool functions directly, including attempts to escape the vault with
  `..` paths.
- [ ] Stretch: the in-app "Ask your notes" panel using the `anthropic` SDK, with the API key read
  from an environment variable.

**Acceptance.** [AI second brain acceptance criteria](features/ai-second-brain.md#acceptance-criteria).

**Depends on.** M8, M9. It does not need the parity point.

**Concepts.** Protocols and APIs, decorators, type hints that become schemas, security (path
traversal), environment variables and secrets. See
[curriculum M12](06-curriculum.md#m12-ai-second-brain).

**Done when:** you have asked Claude a real question about your notes and checked that its answer
cites the right notes.

---

## M13 Fullstack I

**Goal.** A web backend that serves the vault over HTTP, and a small web page that reads and searches
notes in a browser.

**Why now.** This is the start of the fullstack half of the curriculum. Because `core` has no Qt
code, the same vault, links and search code runs inside a web server unchanged. That is the payoff of
[ADR 0004](decisions/0004-core-ui-split.md).

**Deliverables.**

- [ ] A spec for this milestone, written first (`docs/features/web-api.md`), listing the endpoints
  and their acceptance criteria.
- [ ] `sojunote/server/`: a FastAPI app with endpoints for listing notes, reading a note, searching,
  and backlinks. Request and response shapes are Pydantic models.
- [ ] Tests using FastAPI's test client.
- [ ] A small TypeScript + Vite web client that lists, searches and shows notes (read-only). It
  reuses what you learned in collab-poc.
- [ ] Runs on `localhost` only. There is no authentication yet, so it must not be exposed to the
  network.

**Acceptance.** The criteria in the M13 spec you write. At minimum: every endpoint has a passing
test, and the web client can search for a word and open the matching note.

**Depends on.** M8, M9 (and M2, M3).

**Concepts.** HTTP, REST, JSON APIs, FastAPI, Pydantic, async basics, TypeScript `fetch`. See
[curriculum M13](06-curriculum.md#m13-fullstack-i).

**Done when:** the API docs page that FastAPI generates lists every endpoint, and you can explain
each request and response.

---

## M14 Fullstack II

**Goal.** Make the web side safe for real users and put it on a real server. Then revisit real-time
collaboration.

**Why now.** M13 runs only on your machine with no login. This milestone covers what every real web
app needs.

**Stages.** This is bigger than three weeks. Split it before starting:

- **M14a:** authentication and Postgres.
- **M14b:** Docker, deployment, HTTPS, secrets and CI/CD, then collab revisited.

**Deliverables.**

- [ ] A spec for each stage, written before the code.
- [ ] Authentication: password hashing, sessions or tokens, and protected endpoints.
- [ ] Postgres for the data that doesn't belong in files (users, sessions), with migrations.
- [ ] A Docker image for the server, and a deployment with HTTPS and secrets kept out of the repo.
- [ ] CI builds and tests the image.
- [ ] collab-poc revisited: real identity instead of the client-chosen `?role=`, and persistence. See
  [collaboration](features/collaboration.md).

**Acceptance.** The criteria in the M14 specs. At minimum: requests without a valid login are
refused, no secret is in git, and the deployed app works over HTTPS.

**Depends on.** M13.

**Concepts.** Authentication, password hashing, Postgres, Docker, deployment, CI/CD. See
[curriculum M14](06-curriculum.md#m14-fullstack-ii).

**Done when:** someone else can log in to your deployed sojunote and read only what they are allowed
to read.
