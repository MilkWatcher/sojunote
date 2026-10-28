# 0002 — Edit notes as Markdown text ("source mode")

- **Status:** Proposed — awaiting owner review
- **Date:** 2026-10-26

## Context

[ADR 0001](0001-markdown-vault.md) decided that notes are Markdown files. That leaves a second
question: **what does the editor hold while you type?**

Today `pad.py` uses a **rich-text** editor, `PadEditor(QTextEdit)` ([pad.py:287](../../pad.py#L287)).
Rich text means the editor stores formatting (bold, colours, sizes) as hidden attributes on the
characters, and you never see markup. `pad.py` saves it with `toHtml()`
([pad.py:1600](../../pad.py#L1600)) and loads it with `setHtml()` ([pad.py:1557](../../pad.py#L1557)).

To store Markdown, there are two broad ways:

1. Keep a rich-text editor and **convert** to Markdown on save and back on load. Qt has
   `QTextDocument.toMarkdown()` and `setMarkdown()` for this (since Qt 5.14).
2. Make the Markdown **text itself** the thing you edit, and only *colour* it on screen. This is how
   Obsidian's "source mode" works.

The research tested option 1 carefully on the Qt in use (Qt 5.15.2, bundled with PyQt5 5.15.11)
and benchmarked both options. The details are in the research note `qt.md`; the main results are:

**Qt's Markdown conversion loses or corrupts content** (verified by running it):

- **Tables break.** `toMarkdown()` writes tables compactly (`|A|B|`), and Qt 5.15.2 cannot parse its
  own output. On the second load the table becomes one paragraph.
- **Underline turns into italic.** Underline is written as `_text_`, which reloads as italic.
- **Nothing is escaped.** If you type `# not a heading` as normal text, it is saved raw and comes back
  as a heading. `2\*3\*4` comes back as `2*3*4`.
- **A code block right after a quote is swallowed into the quote.**
- **It is not stable.** Running load → save twice gives a different file each time.
- Text colour, highlight colour, font family, font size and image size are dropped.
- On the `offscreen` test platform (which has no fonts on this machine), `toMarkdown()` silently
  dropped `**bold**`, `*italic*` and `` `code` `` markers; on the normal Windows platform it kept
  them. The likely cause is that Qt decides emphasis from the resolved font, but that cause is
  **not verified**.

**Plain text is much faster** (20,000-line note, 100 key presses, PyQt5 on this machine):

| Editor | Load | Keystroke (median) |
|--------|------|--------------------|
| `QPlainTextEdit` + Markdown highlighter | 266–276 ms | 0.18–0.22 ms |
| `QTextEdit` rich text loaded with `setMarkdown` | 3,053–3,273 ms | 3.19–3.24 ms |

That is about **12× faster to load** and about **15–25× cheaper per keystroke** (the 25× compares
against `QTextEdit` holding plain text, 4.77–5.76 ms). Qt's own documentation says `QPlainTextEdit`
"is optimized to handle large documents and to respond quickly to user input"
([Qt docs](https://doc.qt.io/qt-6/qplaintextedit.html)).

Whether Qt 6's Markdown writer fixes the table and escaping bugs is **not verified** (Qt 6 was not
installed during research). This decision does not depend on it.

## Options considered

| Option | Good | Bad |
|--------|------|-----|
| **A. Source mode:** Markdown text in `QPlainTextEdit`, styled by a `QSyntaxHighlighter` | Saving is exact by construction: the file *is* the text. Fastest measured option. Needs only strings and regular expressions, which the owner already knows. Same text that the link parser, search and AI read. | Markers like `#` and `**` stay visible. No inline images or rich tables. |
| B. Rich text in `QTextEdit`, converted with `toMarkdown()` / `setMarkdown()` | Looks like a word processor; markers hidden | Every loss and bug listed above. ~3 s to open a 20k-line note. Needs `QTextCursor` and block/character formats plus workarounds. |
| C. Rich text in `QTextEdit` with our own Markdown writer (walk the document, write Markdown) | Could avoid Qt's writer bugs | A large, subtle piece of code to write and test; still the slower editor; formatting with no Markdown form still has nowhere to go |
| D. A web-based Markdown editor inside `QWebEngineView` | Could offer live preview | Adds a JavaScript stack, the large WebEngine module, and a Python↔JS bridge. **Not researched.** |

## Decision

**Option A.** The note's Markdown text is the single source of truth. It is edited in a
`QPlainTextEdit`, and a `QSyntaxHighlighter` styles it on screen:

- headings `#` … `######` (larger, bold),
- `**bold**`, `*italic*`, `` `inline code` `` and fenced code blocks (with per-language colours),
- `[[wikilinks]]` and `[text](url)` links,
- `==highlight==` (Obsidian's highlight syntax).

A **syntax highlighter** is a Qt class that runs a function on each line (block) as it changes and
applies colours and font styles to parts of it, without changing the text. Saving writes
`toPlainText()`; nothing is converted.

Editing commands (Ctrl+B, Ctrl+1 for heading 1, Ctrl+Enter for a task checkbox, and so on) are
**text edits**: they insert or remove Markdown markers. The full list is in
[keybindings.md](../keybindings.md). Qt's `QShortcut` + a regex rewrite of the line inside one undo
step was verified to work for headings (qt.md §2), including returning to body text and undoing in
one step.

## Consequences

**What changes compared with today's `pad.py`:**

| `pad.py` today | New editor | Result |
|----------------|------------|--------|
| Bold, italic (Ctrl+B, Ctrl+I) | `**bold**`, `*italic*` | **Survives.** Markers visible; text styled |
| Headings H1–H3 as font sizes on characters ([pad.py:1771](../../pad.py#L1771)) | `#` to `######` at the start of a line; Ctrl+1..6, Ctrl+0 | **Survives and improves.** Real, line-based headings that the outline can read |
| Code blocks with a language (already typed as ```` ``` ```` fences, [pad.py:1695](../../pad.py#L1695)) | Same fences; per-language colours ported | **Survives** |
| Highlight colours (7 presets + custom, [pad.py:1652](../../pad.py#L1652)) | One highlight style, `==text==`, colour from the theme | **Changes.** Only one highlight colour |
| Links: a URL anchor ([pad.py:1680](../../pad.py#L1680)) | Ctrl+K inserts a `[[wikilink]]`; web links are typed as `[text](url)` | **Changes** |
| Bullet and numbered lists (Qt list objects, [pad.py:1724](../../pad.py#L1724)) | Typed as `- item` and `1. item` | **Changes.** Plain Markdown text |
| Checkboxes as the characters ☐/☑ ([pad.py:1742](../../pad.py#L1742)) | `- [ ]` / `- [x]`, toggled with Ctrl+Enter | **Changes.** Standard task-list syntax |
| Tables with column widths ([pad.py:1709](../../pad.py#L1709)) | Markdown pipe tables, as plain text | **Changes.** No grid or column widths on screen |
| Inline images stored as base64 inside the HTML ([pad.py:1748](../../pad.py#L1748)), resize and align | Image files in `attachments/`, referenced from the text (for example `![[diagram.png]]`) and shown as text | **Changes.** No inline picture for now; size and alignment dropped |
| Underline (Ctrl+U, [pad.py:1634](../../pad.py#L1634)) | — | **Dropped.** Markdown has no underline |
| Text colours (10 presets + custom, [pad.py:1642](../../pad.py#L1642)) | — | **Dropped** |
| Font family per selection ([pad.py:1777](../../pad.py#L1777)) | One editor font, set in the theme | **Dropped** |

Other consequences:

- **Saving is exact.** What you see in the editor is byte-for-byte what is in the file (apart from
  line endings, which are always written as `\n`; see the [architecture](../03-architecture.md#4-the-vault-on-disk)).
- **Find & replace works on the real text.** Today "Replace All" runs on the HTML source and can
  match tag names ([pad.py:603](../../pad.py#L603)). That problem disappears.
- **One format everywhere.** The outline, link index, search index, MCP server and a future web
  client all read the same Markdown text the editor shows.
- **Possible later features, not promised:** an inline image preview under an image line; hiding
  markers on lines the cursor is not on ("live preview", which is **not researched** and would need
  custom work); section folding, which was verified to work in `QPlainTextEdit` with
  `block.setVisible(False)` plus `markContentsDirty` (qt.md §5).
- **The heading-on-Enter trap goes away.** In a rich-text editor, pressing Enter at the end of a
  heading makes the next line a heading too (verified, qt.md §2). In source mode, the next line is
  plain text unless you type `#`.
- **Benchmarks were on Qt 5.15.2 / PyQt5.** The new app uses PySide6 ([ADR 0003](0003-pyside6.md)),
  so M4 re-measures against the [performance budgets](../03-architecture.md#8-performance-budgets).
- **Importing old `.html` notes** needs a one-time converter, covered in the
  [migration plan](../03-architecture.md#10-migration-plan-from-padpy).
