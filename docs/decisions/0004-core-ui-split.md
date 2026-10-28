# 0004 — Split the code into a Qt-free core and thin front ends

- **Status:** Proposed — awaiting owner review
- **Date:** 2026-10-26

## Context

`pad.py` is one file of 1,850 lines. File reading and writing, canvas serialisation, find & replace
and formatting rules all live inside widget methods that also open dialogs. Two verified
consequences (research finding *single-file-untestable*):

- **Every test would need Qt.** Logic can be tested today, but only by importing PyQt5 and creating a
  `QApplication`, because nothing is separated from the widgets. CI does not install PyQt5, so it
  cannot even import `pad.py`.
- **Small bugs go unnoticed.** Several verified bugs are the kind a five-line test catches: "Replace
  All" running on HTML ([pad.py:603](../../pad.py#L603)), canvas stacking order flipping on save
  ([pad.py:923](../../pad.py#L923)), and `save_file` returning `True` after a failed write
  ([pad.py:1567](../../pad.py#L1567)). The first headless test of the canvas crashed immediately at
  [pad.py:769](../../pad.py#L769).

The roadmap adds features that are pure data processing: a vault, Markdown parsing, a link index,
search, graph layout, an MCP server and later a web server. Two of those (the MCP server and the web
server) run **without any window**.

## Options considered

| Option | Good | Bad |
|--------|------|-----|
| Keep one file and keep adding to it | No restructuring | Already 1,850 lines; untestable without Qt; the MCP and web servers would have to import a GUI file |
| Split into files by feature, each mixing Qt and logic | Smaller files | Still needs Qt for every test; servers still depend on Qt |
| **A Qt-free `core` package with thin `ui`, `ai` and `server` front ends** | Core is tested quickly with plain pytest; the same core serves the desktop app, the MCP server and the web server; core never needs porting when the toolkit changes | More files and imports to understand at first; needs discipline (enforced by a test) |
| A heavier pattern (full MVC framework, Qt models everywhere, QML) | Familiar to large teams | Far more concepts than this app needs; ties logic to Qt again |

## Decision

1. **Package layout.** The new app is the package `sojunote`, run with `python -m sojunote`:

   | Package | Contains | May import |
   |---------|----------|------------|
   | `sojunote/core/` | `vault`, `markdown`, `links`, `search`, `graph_layout`, `canvas_model`, `settings` | The standard library only (third-party pure-Python libraries need a reason) |
   | `sojunote/ui/` | PySide6 widgets: `app`, `main_window`, `theme`, `keymap`, `editor`, `highlighter`, panels, `graph_view`, `canvas_view` | `core`, PySide6 |
   | `sojunote/ai/` | `mcp_server` | `core`, `mcp` |
   | `sojunote/server/` | FastAPI app (M13) | `core`, FastAPI |
   | `tests/` | pytest tests | anything |

   The one-line description of every module is in the [architecture](../03-architecture.md#2-package-layout).

2. **The dependency rule.** `ui`, `ai` and `server` may import `core`. **`core` never imports Qt**
   (neither PySide6 nor PyQt5), and never imports `ui`, `ai` or `server`. A test enforces this by
   importing every core module in a fresh Python process and checking `sys.modules`.

3. **The SQLite index is a disposable cache.** Search data and the link index may be stored in
   `<vault>/.sojunote/index.db`, but the Markdown and canvas files are always the source of truth.
   Deleting `.sojunote/` must never lose anything; the app rebuilds it from the files. This follows
   [ADR 0001](0001-markdown-vault.md).

4. **One place for cross-cutting UI concerns.** Colours, fonts and the stylesheet live only in
   `ui/theme.py`. Every keyboard shortcut is registered once, in `ui/keymap.py`, from the list in
   [keybindings.md](../keybindings.md).

## Consequences

- **Fast, simple tests.** Core tests use plain values and pytest's `tmp_path` folder. No
  `QApplication`, no window, no font problems.
- **CI can test the core without Qt.** Qt is only needed for UI tests, which come later and are fewer.
- **Reuse is free.** The MCP server (M12) and the FastAPI server (M13) call the same `Vault`,
  `LinkIndex` and search functions the desktop app uses.
- **Widgets stay thin.** A widget's job is "show data, forward the user's action to core". If a
  widget method grows logic that could be tested without a screen, that logic moves to `core`.
- **Boundary types are plain.** Core returns `str`, `list`, `dict`, `dataclass` objects and
  `pathlib.Path`, never Qt types such as `QPointF` or `QColor`. Canvas coordinates in
  `canvas_model.py` are plain numbers; `canvas_view.py` converts them.
- **Some things genuinely need Qt** and therefore cannot live in core: for example converting legacy
  Qt-HTML notes, or anything that measures fonts. Those go in `ui/` or in a one-off tool.
- **Learning cost:** the owner must be comfortable with packages, `__init__.py`, relative vs absolute
  imports and `python -m`. That is a deliberate lesson in M1 (see the [curriculum](../06-curriculum.md)).
- **Threads talk through plain data.** Because core functions take and return plain values, they can
  run in a background thread and send results to the UI by signal
  ([architecture: threading](../03-architecture.md#6-threading-model)).
