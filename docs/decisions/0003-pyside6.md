# 0003 — Build the new app on PySide6 (Qt 6)

- **Status:** Proposed — awaiting owner review
- **Date:** 2026-10-26

## Context

`pad.py` uses **PyQt5 5.15.11**. PyQt5 is a **binding**: a Python package that lets Python code use
Qt, a C++ GUI toolkit. The PyQt5 wheel installed here bundles **Qt 5.15.2** (verified by printing
`QT_VERSION_STR`).

Qt 5 is at the end of its life:

- Qt 5.15 standard support ended "2023-05-26 (Qt Legacy licenses) 2025-05-26 (Qt Subscription license
  holders only)", with paid Extended Security Maintenance after that
  ([Qt releases page](https://doc.qt.io/qt-6/qt-releases.html)).
- Qt 5.15.19 (May 2025) was "the very last Qt 5.15 release", for subscription holders only
  ([Qt blog](https://www.qt.io/blog/commercial-lts-qt-5.15.19-released)).
- So the Qt inside our PyQt5 wheel, 5.15.2, gets none of the later 5.15 fixes. Its Markdown writer
  bugs are listed in [ADR 0002](0002-plain-markdown-editor.md).
- The latest PyQt5 release is 5.15.11, from 19 Jul 2024 ([PyPI](https://pypi.org/project/PyQt5/)).

Qt 6 is the supported line. From the [Qt releases page](https://doc.qt.io/qt-6/qt-releases.html)
(checked 2026-10-28):

| Qt version | Standard support until |
|------------|------------------------|
| 6.12 | 2031-09-30 |
| 6.11 | 2027-03-17 |
| 6.8 LTS | 2029-10-08 |

The same page says "Since Qt 6.8 LTS, every fourth minor Qt version gets additional LTS releases"
and "Starting with version 6.8.0, the LTS versions are supported for five years". By that rule 6.12
is the next **LTS** (long-term support) version, which matches its 2031 date, although the table
does not label it "LTS" yet. Note also: "immediate access to LTS releases is limited to commercial
customers". Open-source users get the early patch releases; after that, the practical path is to
move to the next minor version.

There are two Python bindings for Qt 6:

- **PyQt6** (Riverbank): licensed "under the GNU GPL v3 and the Riverbank Commercial License"
  ([Riverbank](https://www.riverbankcomputing.com/software/pyqt/)).
- **PySide6** (The Qt Company's official "Qt for Python"): licensed
  "LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only" ([PyPI](https://pypi.org/project/PySide6/)).
  The **LGPL** lets you ship an app that uses the library without making the app itself GPL. (This is
  a summary, not legal advice.)

**Is PySide6 available for this Python?** Checked against
[pypi.org/pypi/PySide6/json](https://pypi.org/pypi/PySide6/json) on 2026-10-28:

- Latest version: **PySide6 6.12.0**, uploaded 2026-10-08. (A 6.11.3 patch release was uploaded later,
  on 2026-10-26, for the older 6.11 line.)
- `requires_python`: `>=3.10, <3.16`. Classifiers list Python 3.10 to 3.15.
- Windows x64 wheel: `pyside6_essentials-6.12.0-cp310-abi3-win_amd64.whl` (82.2 MB). **`abi3`** means
  "built against Python's stable ABI": one wheel works on CPython 3.10 and every newer version,
  so it covers the owner's **Python 3.13**.
- `PySide6` itself is a small package (0.6 MB) that pulls in `PySide6_Essentials`, `PySide6_Addons`
  (40.5 MB), `PySide6_WebEngine` and `PySide6_Pdf`. **`PySide6-Essentials`** alone contains the
  modules this app needs: QtCore, QtGui, QtWidgets, QtSvg, QtTest, QtConcurrent and more
  ([PyPI](https://pypi.org/project/PySide6-Essentials/)).
- Not yet done: actually installing it here. That happens in M1/M4.

## Options considered

| Option | Good | Bad |
|--------|------|-----|
| Stay on PyQt5 | Nothing to learn; `pad.py` already works | Qt 5.15.2 is out of support and has known bugs; PyQt5 last released Jul 2024; GPL/commercial only |
| PyQt6 | Supported Qt 6; API very close to PyQt5 | GPL or paid commercial licence |
| **PySide6** | Official Qt binding; Qt 6 LTS line; LGPL; wheels for Python 3.13 on Windows; supported by pytest-qt | Small API differences from PyQt5 to learn (below); a second toolkit while `pad.py` is still used |
| Non-Qt GUI (Tkinter, a web front end in Electron or Tauri) | Tkinter ships with Python; web skills transfer | Throws away existing Qt knowledge and the measurements already made with Qt; Tkinter's text and canvas widgets were not researched or benchmarked; a web shell means a second language for the core UI |

## Decision

**New code targets PySide6** (Qt 6, the 6.12 line or newer). The dependency is
**`PySide6-Essentials`**; you still write `from PySide6.QtWidgets import ...`. Pin a minor version
range in `pyproject.toml` (for example `>=6.12,<6.13`) and raise it on purpose.

**`pad.py` stays on PyQt5** as the "legacy app" and daily driver until the new app reaches parity at
milestone M11. Then it is retired. `pad.py` is not ported line by line: the new app is a fresh
package ([ADR 0004](0004-core-ui-split.md)). The new app gets its own virtual environment in M1, so
the two toolkits do not need to share one.

## Consequences

**Differences a learner coming from `pad.py` (PyQt5) will hit.** The Qt for Python porting guide is
written for PySide2 → PySide6, but its Qt 6 changes apply equally when coming from PyQt5, because both
wrap the same Qt API.

| In `pad.py` (PyQt5) | In PySide6 | Source |
|---------------------|------------|--------|
| `changed = pyqtSignal()` ([pad.py:790](../../pad.py#L790)) | `changed = Signal()`, `@Slot(...)`, imported from `PySide6.QtCore` | [Signals and Slots tutorial](https://doc.qt.io/qtforpython-6/tutorials/basictutorial/signals_and_slots.html) |
| `app.exec_()`, `dlg.exec_()`, `menu.exec_(...)` ([pad.py:1846](../../pad.py#L1846), [pad.py:451](../../pad.py#L451)) | `app.exec()`. "Functions named exec_ (classes QCoreApplication, QDialog, QEventLoop) have been renamed to exec which became possible in Python 3." | [Porting guide](https://doc.qt.io/qtforpython-6/faq/porting_from2.html) |
| `Qt.AlignLeft`, `Qt.AlignCenter` ([pad.py:417](../../pad.py#L417), [pad.py:218](../../pad.py#L218)) | Recommended: the full name, `Qt.AlignmentFlag.AlignLeft`. PySide6 uses real Python enums. A "forgiveness mode" still accepts the short form for enums that live inside a class, but editor autocompletion only offers the full form, and enums at module level (such as `QtMsgType`) need the full form. | [Considerations: the new Python enums](https://doc.qt.io/qtforpython-6/considerations.html) |
| `QAction`, `QShortcut` imported from `QtWidgets` ([pad.py:11](../../pad.py#L11), [pad.py:17](../../pad.py#L17)) | Imported from `PySide6.QtGui`: "QAction and QShortcut have been moved from QtWidgets to QtGui" | [Porting guide](https://doc.qt.io/qtforpython-6/faq/porting_from2.html) |
| `event.pos()` on mouse events ([pad.py:378](../../pad.py#L378)) | `event.position()`, which returns a `QPointF`; `pos()` is deprecated | [Porting guide](https://doc.qt.io/qtforpython-6/faq/porting_from2.html) |
| High-DPI attributes such as `Qt.AA_EnableHighDpiScaling` | Not needed: "High DPI is by default enabled in Qt 6 and cannot be turned off" | [Porting guide](https://doc.qt.io/qtforpython-6/faq/porting_from2.html) |

Python enums also differ in small ways: they "don't allow undefined values" and "rarely inherit from
int" ([Considerations](https://doc.qt.io/qtforpython-6/considerations.html)). Code that does
arithmetic on enum values may need `.value`.

Other consequences:

- **CI must change.** PySide6 needs Python 3.10 or newer, and CI currently tests 3.9–3.11. M1 updates
  the matrix.
- **Testing:** pytest-qt 4.5.0 supports PySide6 (see the [architecture](../03-architecture.md#9-testing-strategy)).
- **Download size:** about 82 MB for the Essentials wheel on Windows. Not a problem for development; it
  matters later if the app is packaged as an `.exe` (the current PyQt5 exe is already about 108 MB).
- **Benchmarks must be re-run.** All editor measurements so far are on PyQt5 / Qt 5.15.2.
- **Two toolkits for a while.** Until M11 the owner reads PyQt5 code in `pad.py` and writes PySide6
  code in `sojunote/`. The table above is the cheat sheet.
- **Whether Qt 6 fixes the Qt 5.15.2 Markdown-writer bugs is not verified.** It does not matter for
  the editor, because [ADR 0002](0002-plain-markdown-editor.md) does not use Qt's Markdown writer.
