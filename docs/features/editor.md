# Feature: the Markdown source editor

## Summary

The note editor shows a note's Markdown **text** exactly as it is stored in the `.md` file, and
styles it as you type: headings are bigger, bold looks bold, links and tags are coloured. The
markers (`#`, `**`, `[[ ]]`) stay visible. Obsidian calls this "source mode".

The text in the editor *is* the note. Saving writes that text to disk unchanged, so nothing is lost
in a conversion. This is the decision in
[ADR 0002](../decisions/0002-plain-markdown-editor.md). Its main reasons, all measured on this
machine (qt.md §1, §3):

- Qt 5.15.2's rich-text Markdown export (`toMarkdown`) loses or corrupts content. Tables can't be
  re-read, underline turns into italic, nothing is escaped, and running the round trip twice gives a
  different result each time.
- A plain-text editor loaded a 20,000-line note about 12× faster, and each keystroke cost about
  15–25× less.

Terms used here (all in the [glossary](../glossary.md)):

- **`QPlainTextEdit`** is Qt's plain-text editing widget.
- A **block** is one line of text in the editor. Qt's word is "block"; in a plain-text editor it is
  one paragraph, which means one line ending in `\n`.
- A **highlighter** (`QSyntaxHighlighter`) is a Qt class that colours text on screen without
  changing the text itself.
- The **caret** is the blinking text cursor.
- An **edit block** is a group of changes that undo treats as one step.
- **Debounce** means waiting until the user pauses, then doing the work once.

## Milestone(s)

| Milestone | What this spec delivers |
|-----------|-------------------------|
| **M4** New editor shell | `ui/editor.py` on `QPlainTextEdit`, `ui/highlighter.py`, theme fonts and colours from `ui/theme.py`, open and save a vault note, autosave, zoom |
| **M5** Keyboard-first editing | Heading commands, inline formatting, link, code block, checkbox, auto-pairing, undo grouping, find and replace, line numbers |
| M8 | `Ctrl+Click` follows links. Unresolved links get their own colour. Specified in the [links & backlinks spec](links-and-backlinks.md), not here |

If M5 runs long, find & replace and line numbers are the first things to move to a follow-up
milestone.

## User stories

- As a writer, I type Markdown and immediately see headings, bold, links and code styled, without a
  separate preview pane.
- As a keyboard user, I turn the current line into a heading with `Ctrl+2`, press `Ctrl+2` again to
  turn it back, and never touch the mouse.
- As someone with long notes, I open a 20,000-line note in well under a second and typing never
  stutters.
- As someone who has lost work before, I never press Save. My note is on disk a second after I stop
  typing, and a crash during a save can't empty the file.
- As a careful editor, I press `Ctrl+Z` once to undo a whole command such as "make heading" or
  "replace all", not a dozen invisible steps.
- As a writer of normal English, I type `don't` and get `don't`, not `don't'`.

## Behaviour

### What the highlighter styles

All colours, sizes and fonts come from `ui/theme.py`. The highlighter never hard-codes them; see
[magic-numbers-and-colours](../known-issues.md#magic-numbers-and-colours).

| Element | Markdown | Style |
|---------|----------|-------|
| Heading 1–6 | `#` … `######` at line start (up to 3 leading spaces), then a space or the end of the line | Whole line bold, sized by level (H1 largest, H6 about body size). The `#` markers are dimmed |
| Bold | `**text**` | Bold. Markers dimmed |
| Italic | `*text*` | Italic. Markers dimmed |
| Bold + italic | `***text***` | Bold italic |
| Highlight | `==text==` | Accent background (Obsidian's highlight syntax). Markers dimmed |
| Inline code | `` `code` `` (also ``` ``code`` ```) | Monospace with a code background. **Nothing inside is styled as Markdown** |
| Fenced code block | A line opening with ```` ``` ```` or `~~~` (optionally followed by a language), through the matching closing fence | Fence lines dimmed. The language name (e.g. `python`) is shown as a small, dim label. Lines inside are monospace and are **never** styled as headings, links or tags |
| Wikilink | `[[Note]]`, `[[Note\|alias]]`, `[[Note#Heading]]`, `![[image.png]]` | Link colour. Brackets dimmed. Unresolved links get a different colour from M8 |
| Tag | `#idea`, `#inbox/to-read` | Tag colour. `#1984` (digits only) is **not** a tag, and neither is `# Heading` |
| Task | `- [ ] todo`, `- [x] done` | The checkbox is styled. Done tasks are dimmed (optionally struck through) |
| Front matter | `---` on line 1 through the next `---` | Dimmed, as metadata |

**Edge cases:**

- Lines inside a fenced code block are code, even if they look like `# Heading` or `[[link]]`. The
  same rule is used by the outline and by `core.markdown`, so all three agree.
- A closing fence must use the same character as the opening one (`` ` `` or `~`) and be at least
  as long. A shorter inner `~~~` inside a `~~~~` block does not close it. This rule comes from the
  tested parser in tech.md §3.
- An unclosed fence styles everything to the end of the note as code. This is correct Markdown, and
  it is what you see while typing a new block.
- Emphasis (`**`, `*`, `==`) is styled **within one line only**. CommonMark allows emphasis to span
  lines within a paragraph, but styling that would need multi-line state for every construct. It is
  out of scope for now.
- Markers inside inline code are not styled: `` `**not bold**` `` stays plain code.
- Optional per-language colouring inside code fences can be ported from `pad.py`'s `SYNTAX_RULES`
  ([pad.py:81](../../pad.py#L81)). Port it with the rule-order bug fixed: use one combined regex so
  the first token wins
  ([highlighter-rule-order](../known-issues.md#highlighter-rule-order)). This is a stretch goal
  for M4.

### Heading commands

Keys: `Ctrl+1`…`Ctrl+6`, `Ctrl+0`, `Alt+Shift+Right` (demote), `Alt+Shift+Left` (promote).

A heading in this editor is simply a line that starts with `#` markers. Changing a heading means
rewriting that line's **prefix**. This replaces `pad.py`'s approach, which only enlarged characters
and never made a real heading ([heading-not-line-based](../known-issues.md#heading-not-line-based),
[pad.py:1771](../../pad.py#L1771)).

**Which lines change (the "target lines"):**

- With no selection: the caret's line.
- With a selection: every line the selection touches. A selection that ends at the very start of a
  line (column 0) does not include that line. Most editors behave this way, because selecting whole
  lines by dragging down ends at column 0 of the next line.
- Lines inside a fenced code block are **never** changed. A `#` there is a code comment, not a
  heading. If every target line is inside a fence, the command does nothing.

**`Ctrl+N` (N = 1…6), the toggle rule:**

- **One line:**
  - If it is already level N, it becomes body text.
  - Otherwise it becomes level N, replacing any existing level.
  - Examples: `my idea` + `Ctrl+2` gives `## my idea`. Press `Ctrl+2` again and it is back to
    `my idea`. `### x` + `Ctrl+1` gives `# x`.
- **An empty line:** becomes `## ` (for `Ctrl+2`) with the caret at the end, ready to type the
  heading.
- **Several lines:** blank lines are skipped.
  - If every non-blank target line is already level N, they all become body text.
  - Otherwise they all become level N.
  - One rule for the whole selection keeps a mixed selection predictable.

**`Ctrl+0`:** every target line becomes body text. Lines that are already body text are unchanged.

**Promote and demote:**

- `Alt+Shift+Left` promotes each heading line by one level (`###` → `##`). `Alt+Shift+Right` demotes
  by one level (`##` → `###`).
- Each line moves independently, so a selected section keeps its internal structure.
- Level 1 can't be promoted further and level 6 can't be demoted further; those lines stay as they
  are.
- Body lines are unchanged by both commands.

**What counts as an existing heading prefix:**

- Up to 3 spaces, then 1–6 `#`, then spaces or tabs, or the end of the line.
- The new prefix is always written at column 0 as N `#` and one space.
- The rest of the line is kept exactly, including list markers: `- item` + `Ctrl+2` gives `## - item`.
- `#tag` at the start of a line is a tag, not a heading, because there is no space after the `#`.
  `Ctrl+1` on it gives `# #tag`.
- Seven or more `#` is not a heading.

**Caret and selection:**

- The caret stays on the **same character of the line's content**. With the caret on `idea` in
  `my idea here`, `Ctrl+2` makes the line `## my idea here` and the caret is still before `idea`.
  This was verified for the single-line case in qt.md §2: column 3 became column 6, and the
  character under the caret was still `idea`.
- If the caret was inside the old `#` prefix, it moves to the start of the content.
- A selection keeps covering the same text. Map both ends, the anchor and the position, the same
  way.

**Undo and no-ops:**

- Each command is **one undo step**, even across many lines. qt.md §2 verified one undo per command
  for the single-line case.
- If the command would not change any text, for example `Ctrl+0` on body text, it makes **no edit
  at all**. That means no empty undo step and no "modified" mark.

### Inline formatting commands

Keys: `Ctrl+B` (`**`), `Ctrl+I` (`*`), `Ctrl+Shift+H` (`==`), `Ctrl+E` (`` ` ``).

| Situation | Result |
|-----------|--------|
| Selection, not wrapped | Wrap it: `word` → `**word**`. The selection still covers `word` (not the markers) |
| Selection already wrapped: the markers sit just outside the selection, or the selection includes them | Unwrap: remove the markers and keep the text selected |
| No selection | Insert the pair (`****`) and put the caret between: `**|**` |
| No selection, caret between an empty pair (`**|**`) | Remove the pair. Pressing the key twice therefore undoes itself |
| Selection with spaces at the ends (`word `) | Wrap only the trimmed text and leave the spaces outside: `**word** `. CommonMark doesn't treat `**word **` as bold |
| Selection spanning several lines | **v1:** do nothing and show "Select text within one line" in the status bar. See Open questions |

Details:

- **Italic vs bold.** When checking whether a selection is already italic, a `*` that is part of
  `**` doesn't count. `**word**` + `Ctrl+I` gives `***word***` (bold italic), not an unwrap.
- **Inline code containing a backtick.** If the selected text contains `` ` ``, wrap it with a
  longer run (``` `` ```) and a space on each side: ``` `` a`b `` ```. Without this, the code span
  would break.
- **Each command is one undo step.**

**Other insert commands:**

- **`Ctrl+K` (insert link):**
  - No selection: insert `[[]]` with the caret between the inner brackets.
  - With a selection on one line: `[[selection]]`.
  - Suggesting note names while you type comes later (M8).
- **`Ctrl+Shift+K` (code block):**
  - Inserts an opening fence line, an empty line and a closing fence line, with the caret right
    after the opening ```` ``` ```` so the language can be typed.
  - If the caret is in the middle of a line, a line break is added first. Fences must start a line.
  - With a selection, the selected lines are wrapped in fences instead.
  - One undo step.

### Checkbox toggle

Key: `Ctrl+Enter` (bound as `Ctrl+Return` and `Ctrl+Enter`; see [keybindings](../keybindings.md)).

| Line before | Line after |
|-------------|------------|
| `buy milk` (plain text) | `- [ ] buy milk` |
| `- buy milk` (list item) | `- [ ] buy milk` |
| `- [ ] buy milk` | `- [x] buy milk` |
| `- [x] buy milk` or `- [X] buy milk` | `- [ ] buy milk` |

- Indentation and the bullet character (`-`, `*`, `+`) are kept. Numbered items such as
  `1. [ ] step` toggle too.
- **Several lines:** if any task line among them is unchecked, all of them become checked.
  Otherwise all become unchecked. Plain lines become unchecked tasks.
- The caret stays on the same content character, as with headings.
- One undo step.
- Lines inside a fenced code block are not changed.

`pad.py` inserted the symbols `☐`/`☑` instead ([pad.py:1742](../../pad.py#L1742)). In a Markdown
vault, `- [ ]` is the standard form, and Obsidian and GitHub read it.

### Auto-pairing

Typing an opening character also inserts its partner.

| You type | Pairs with | Only when |
|----------|-----------|-----------|
| `(` `[` `{` | `)` `]` `}` | The next character is whitespace, the end of the line, or a closing bracket |
| `"` `'` `` ` `` | the same character | **The previous character is not a word character** (letter, digit or `_`) **and** the next character is whitespace, the end of the line, or a closing bracket |

The quote rule fixes `pad.py`'s `don't` → `don't'` bug
([autopair-quotes-in-prose](../known-issues.md#autopair-quotes-in-prose),
[pad.py:354](../../pad.py#L354)). After `n`, a word character, the `'` is typed alone.

- **Typing over a closer.** If you type `)` and the next character is a `)` **that the editor
  auto-inserted**, the caret just moves over it. A closer you typed yourself is never skipped.
  `pad.py` skipped any matching closer. The editor remembers the auto-inserted closers and forgets
  them as soon as the caret leaves the pair.
- **Backspace** right after an opener, with its auto-inserted closer next, deletes both. In every
  other case Backspace deletes one character. In `pad.py`, Backspace inside `don'|'` deleted both
  quotes.
- **With a selection,** typing an opener wraps the selection: select `x`, type `(`, get `(x)`.
- `[[` works naturally: typing `[` twice gives `[[|]]`.
- Typed text from an input method (IME), for example Korean, arrives through a separate Qt event,
  not `keyPressEvent`. Auto-pairing doesn't affect it. **Not yet verified** on a real IME.

### Autosave

- **When.** The note saves **1 second after the last change** (debounced), and immediately on:
  `Ctrl+S`, closing the tab, quitting, and switching to another tab.
  - Saving when the window loses focus is an open question.
  - The 1-second figure matches the "about 1 s" in the
    [architecture](../03-architecture.md#52-type-then-autosave) and is a starting value to tune.
- **Only when needed.** A note that hasn't changed since the last save is not written, so the file's
  modification time doesn't change for nothing. The editor's `document().isModified()` flag is the
  source of truth.
- **How.** The UI takes the text from the editor and calls `core.vault` to write it. The vault does
  an **atomic save**:
  - write a temporary file in the same folder, `flush` and `fsync` it, then `os.replace` it over the
    note;
  - retry a few times on `PermissionError`, because another program may briefly hold the file.
  - See tech.md §7 and the [architecture](../03-architecture.md#52-type-then-autosave).
  - The editor never opens the note file itself.
- **The "modified" mark** (a dot in the tab title) follows the document's `modificationChanged`
  signal. It is cleared with `document().setModified(False)` **only after the write succeeded**.
- **When a save fails:**
  - The note stays marked modified.
  - The status bar shows a message with the reason, and it stays until a save succeeds.
  - The next change, or `Ctrl+S`, retries.
  - Errors are never swallowed. `pad.py` hid every autosave error
    ([autosave-silent-except](../known-issues.md#autosave-silent-except)).
- **Closing a tab** stops its timers and flushes a pending save. It doesn't ask "Discard changes?".
  If that final save fails, a dialog explains why and the tab stays open.
- **Saving never touches the undo history or the caret.** The editor's text is read, never reset.

### Undo grouping

- Typing and the editor's built-in edits use the editor's own undo stack. `Ctrl+Z`,
  `Ctrl+Shift+Z` and `Ctrl+Y` reach it directly; see [keybindings](../keybindings.md).
- **Every command is exactly one undo step:** headings, formatting, checkbox, code block, auto-pair
  and replace-all. Wrap the command's edits in `QTextCursor.beginEditBlock()` …
  `endEditBlock()`.
- **Opening a note** uses `setPlainText`, which clears the undo history. That is correct for a newly
  opened file. Commands must **never** use `setPlainText` or `setHtml` to edit. This was verified:
  after `setPlainText` the undo history was gone (`isUndoAvailable()` → `False`). `pad.py`'s
  replace-all used `setHtml` and so lost the history.
- **The highlighter must never edit the document.** Styling applied in `highlightBlock` creates no
  undo steps and doesn't set the modified flag. This was verified: after highlighting 1,000 lines,
  `isUndoAvailable()` was `False` and `isModified()` was `False`. `pad.py`'s undo bug came from
  changing block formats as real edits
  ([block-format-undo-loop](../known-issues.md#block-format-undo-loop)).

### Line numbers

`Ctrl+L` shows or hides a line-number gutter on the left. The setting is remembered in the app
settings. Line numbers count text lines (blocks), not wrapped screen rows. Hidden (folded) lines
aren't drawn.

### Zoom

- `Ctrl+=` (and `Ctrl++`) zooms in, `Ctrl+-` zooms out, and Reset zoom is in the View menu and the
  command palette.
- Zoom changes the editor's base font size. Headings scale with it.
- The size is clamped to a sensible range (for example 8–32 pt).
- The zoom level is one app-wide setting.

### Find and replace

- `Ctrl+F` opens a slim find bar at the bottom of the note. `Ctrl+H` opens it with a replace field.
- Options: match case, whole word.
- **It searches the note's text, the same text that is saved.** `pad.py`'s Replace All ran
  `str.replace` on the HTML export ([pad.py:608](../../pad.py#L608)). Searching for `b` also changed
  `<body>` and erased the note
  ([replace-all-on-html](../known-issues.md#replace-all-on-html)). Here the text *is* the file, so
  there is no markup to hit.
- **Find next/previous** wraps around at the end or start and says so in the bar. If there is no
  match, the caret and selection **stay where they were**. In `pad.py` a failed find moved the caret
  to the top ([replace-one-case-and-find-wrap](../known-issues.md#replace-one-case-and-find-wrap)).
- **Replace** replaces the current match only if it matches under the **same case rule** as the
  search, then moves to the next match.
- **Replace all:**
  - is one undo step;
  - honours "match case";
  - reports the real number of replacements;
  - can't loop forever, even when the replacement contains the search text (`a` → `aa`).
- The find bar stays open while you edit. `Esc` closes it and returns focus to the note.

## Keybindings

From [keybindings.md](../keybindings.md):

| Key | Command | Milestone |
|-----|---------|-----------|
| `Ctrl+S` | Save now | M4 |
| `Ctrl+=` / `Ctrl+-` | Zoom in / out (reset zoom: View menu or palette) | M4 |
| `Ctrl+Z` / `Ctrl+Shift+Z` / `Ctrl+Y` | Undo / redo (editor's own stack) | M4 |
| `Ctrl+1` … `Ctrl+6` | Heading level 1–6, toggling | M5 |
| `Ctrl+0` | Body text | M5 |
| `Alt+Shift+Right` / `Alt+Shift+Left` | Demote / promote heading | M5 |
| `Ctrl+B` / `Ctrl+I` / `Ctrl+Shift+H` / `Ctrl+E` | Bold / italic / highlight / inline code | M5 |
| `Ctrl+K` | Insert `[[link]]` | M5 |
| `Ctrl+Shift+K` | Code block | M5 |
| `Ctrl+Enter` | Toggle task checkbox | M5 |
| `Ctrl+F` / `Ctrl+H` | Find / find and replace | M5 |
| `Ctrl+L` | Toggle line numbers | M5 |
| `Ctrl+Click` on `[[link]]` | Follow link | M8 |

All of them go through `ui/keymap.py`. The editor widget doesn't create its own `QShortcut`s.

## Data & formats

- **On disk:** a `.md` file in the vault, UTF-8, `\n` line endings
  ([ADR 0001](../decisions/0001-markdown-vault.md)). No styling is stored. The highlighter's colours
  exist only on screen.
- **Highlight** is stored as `==text==` (Obsidian syntax). Text colours, font families, underline,
  inline image rendering and rich tables are not supported (ADR 0002). A table is just Markdown
  text.
- **Line endings.** Reading in Python's default text mode turns `\r\n` into `\n`. Writing in
  default text mode on Windows turns `\n` back into `\r\n`. Verified: writing `"a\nb\n"` gave the
  bytes `a\r\nb\r\n`, and with `newline="\n"` it gave `a\nb\n`. So `core.vault` writes with
  `newline="\n"`. The editor itself always holds `\n`. Verified: `setPlainText("a\r\nb\r\n")`
  followed by `toPlainText()` gave `"a\nb\n"`.
- **Getting the text out exactly.** `toPlainText()` is *nearly* exact. Verified on Qt 5.15.2:
  - These round-trip unchanged: tabs, trailing spaces, trailing blank lines, Korean text, emoji, and
    a leading BOM.
  - **Two characters change:** a no-break space (U+00A0) becomes a normal space, and a Unicode line
    separator (U+2028) becomes `\n`.
  - `document().toRawText()` keeps both. It separates lines with U+2029, so
    `toRawText().replace(" ", "\n")` gives the exact text.
  - Decide in M4 which one to use. If it is `toPlainText()`, write down that no-break spaces are
    normalised. Re-check on PySide6.
- **Settings** used here live outside the vault in the per-user settings file: zoom level and line
  numbers on/off. See `core/settings.py` in the [architecture](../03-architecture.md).

## Implementation notes

These are pointers, not a solution. API names were checked on PyQt5 5.15.11 / Qt 5.15.2 by running
`hasattr` and small scripts. The Qt 6 names below were checked against the Qt 6 reference pages
cited. PySide6 itself is **not installed**, so nothing was run on it.

**Editor widget** (`ui/editor.py`):

- Subclass `QPlainTextEdit`. Qt describes it as "optimized to handle large documents and to respond
  quickly to user input" ([QPlainTextEdit, Qt 6](https://doc.qt.io/qt-6/qplaintextedit.html)).
- Load with `setPlainText`. The 20,000-line note loaded in 266–276 ms with a highlighter attached
  (qt.md §3).
- Each command is a method on the editor, such as `set_heading(level)`. `keymap.py`'s action calls
  it. Tests can call the method directly, which avoids the active-window problem described in
  [keybindings](../keybindings.md#not-yet-verified).

**Headings and other line commands:**

- qt.md §2 verified the approach for one line:
  1. Read the line with `cursor.block().text()`.
  2. Match the old prefix with a regex anchored at `^`.
  3. Select just that prefix and `insertText` the new one, inside `beginEditBlock()`/`endEditBlock()`.
  4. Put the caret back using `positionInBlock()` shifted by the change in prefix length.
- The multi-line rules, the no-op check and the fence check are yours to design. Fence awareness
  can come from the highlighter's block state (see below) or from `core.markdown`.
- `QTextCursor` provides `beginEditBlock`, `endEditBlock` and `joinPreviousEditBlock`. All three were
  checked to exist. The Qt docs say an edit block "should appear as a single operation from an
  undo/redo point of view" ([QTextCursor](https://doc.qt.io/qt-6/qtextcursor.html)).
- Verified: two inserts inside one edit block (`x` → `**x**`) undo in **one** `undo()` call.

**Highlighter** (`ui/highlighter.py`), a subclass of `QSyntaxHighlighter`:

- **`highlightBlock(text)` runs once per block (line)** when that block changes ("called when
  necessary by the rich text engine, i.e. on text blocks which have changed",
  [QSyntaxHighlighter](https://doc.qt.io/qt-6/qsyntaxhighlighter.html)).
  - Verified: typing one character in a plain line of a 1,000-line note ran `highlightBlock`
    **once**.
- **Multi-line state** uses `previousBlockState()` and `setCurrentBlockState()`. Use it for fenced
  code (and front matter) only. The state is an `int`, and `-1` means "not set".
  - When a block's end state changes, Qt re-highlights the following blocks too. Verified: inserting
    ```` ``` ```` at line 10 of 1,000 ran `highlightBlock` for lines 10–999 (990 calls).
  - So opening a fence near the top of a long note costs one pass over the rest of the note. That is
    acceptable because it is rare. But `highlightBlock` must stay cheap.
- **`setFormat` styles the screen only.** "The document itself remains unmodified by the format set
  through this function" (same page).
  - `setFormat` **replaces** the format on its range instead of merging with it. findings.md noted
    this for `pad.py`. So two overlapping styles, such as a link inside bold, need a deliberate
    order: apply the outer style first and the inner one after, or merge with `format(i)` when
    needed.
  - Apply inline-code ranges first and skip other rules inside them.
- **Heading size works per line.** Verified: a highlighter format with `setFontPointSize(20)` made
  a heading line 32 px tall against 18 px for body lines in `QPlainTextEdit`.
- **Full-width code-block background.** `setFormat` colours characters, not the whole line width.
  - Do **not** set block formats from the highlighter or a timer. That edits the document and caused
    `pad.py`'s undo loop.
  - Options: paint the background for visible fenced lines in the editor's paint path, or use
    `extraSelections` with the `QTextFormat.FullWidthSelection` property (both exist; checked with
    `hasattr`).
  - Which one is cheaper is **not yet verified**. Prototype in M4, or accept a character-only
    background first.

**Highlighter performance rules** (performance budget below):

- **Compile each regex once**, at module level or in `__init__`, not inside `highlightBlock`. Python
  caches compiled patterns, so the gain is modest (findings.md measured roughly 10–20 % per line),
  but it keeps the hot function clean.
- **Create each `QTextCharFormat` once**, from `theme.py`. Rebuild them only when the theme or zoom
  changes, then call `rehighlight()` once.
- No work in `highlightBlock` that looks at other lines. Use block state instead.
- The tested regexes for wikilinks, tags, fences and inline code are in tech.md §3:
  - `WIKILINK` with named groups `embed`, `target`, `heading`, `alias`;
  - `TAG`, which rejects `#1984` and `# Heading`;
  - `FENCE` = `^ {0,3}(`{3,}|~{3,})`.
  - Reuse them from `core/markdown.py`, so the editor and the link index agree. `core` must not
    import Qt, but the UI may import `core`.

**Line-number gutter.** Follow Qt's **Code Editor example**
([Qt 5 version](https://doc.qt.io/qt-5/qtwidgets-widgets-codeeditor-example.html); the Qt 6 URL
returned 404 when checked).

- **Width:** reserve the left margin with `setViewportMargins`. Recompute it from the digit count
  on `blockCountChanged`.
- **Repaint and scroll:** the example connects `updateRequest(rect, dy)`. If `dy` is non-zero it
  scrolls the gutter; otherwise it repaints the given strip.
- **Paint:**
  - Start at `firstVisibleBlock()`. Its top is
    `blockBoundingGeometry(block).translated(contentOffset()).top()`.
  - Each block's height comes from `blockBoundingRect(block).height()`.
  - Stop when `top` passes the bottom of the area being painted.
  - Skip blocks where `block.isVisible()` is false.
- **Verified in PyQt5:** all these methods exist. On a subclass, `firstVisibleBlock()` returned
  block 500 after scrolling to line 500.
- In Qt 6 these four painting helpers are **protected** members
  ([QPlainTextEdit, Qt 6](https://doc.qt.io/qt-6/qplaintextedit.html)). So put the paint method on
  your editor subclass, as the example does (`lineNumberAreaPaintEvent`), and let the small gutter
  widget call it. Whether PySide6 lets another object call them directly is **not verified**.
- This replaces `pad.py`'s gutter, which walked from line 1 on every repaint: about 55–61 ms per
  repaint at the end of a 20,000-line note
  ([gutter-paint-from-top](../known-issues.md#gutter-paint-from-top),
  [pad.py:531](../../pad.py#L531)).

**Zoom:**

- `QPlainTextEdit.zoomIn()`/`zoomOut()` exist (Qt 6: public slots taking an optional `range`).
- **Verified trap:** with a stylesheet `font-size` on the editor, `zoomIn(2)` changed nothing,
  whether the size was in `px` (stayed 14 px) or in `pt` (stayed 14 pt). With the font set in code
  (`setFont`, 11 pt) and no stylesheet font-size, `zoomIn(2)` gave 13 pt.
- So **`theme.py` sets the editor font in code, never in the stylesheet.** This is the same root
  cause as [zoom-does-nothing](../known-issues.md#zoom-does-nothing) ([pad.py:182](../../pad.py#L182)).
- Heading formats use absolute point sizes, so after a zoom rebuild them from the new base size and
  call `rehighlight()`.
- **Tab width:** recompute `setTabStopDistance(QFontMetricsF(font).horizontalAdvance(' ') * 4)`
  whenever the font changes. Verified: 32.0 px for Consolas 11 pt, where a space is 8 px.
  - `pad.py` measured the font before the stylesheet applied, and used 5 instead of 4
    ([tab-width-wrong](../known-issues.md#tab-width-wrong)).
  - findings.md verified reacting to `QEvent.FontChange` in `changeEvent` as a fix.

**Find and replace:**

- Use `QTextDocument.find(text_or_regex, from_position_or_cursor, flags)`. Verified:
  - The default search is **case-insensitive**. Searching `apple` matched `Apple`.
  - `FindCaseSensitively` skipped `Apple` and matched `apple`.
  - Literal `<p>` and `a < b` are found as typed.
  - The flags `FindBackward`, `FindCaseSensitively` and `FindWholeWords` exist.
  - A `QRegularExpression` overload exists for a later regex option.
- **Replace all:**
  - Loop `find`, and replace through the returned `QTextCursor`, all inside one edit block.
  - Continue each search **from the end of the replacement**, which is what prevents the `a` → `aa`
    infinite loop.
  - Count as you go.

**Autosave timer:**

- Use a single-shot `QTimer`, restarted from the document's `contentsChange` signal. The debounce
  pattern was verified in qt.md §4.
- Stop it and save immediately on close.
- The text extraction cost was measured at 1.0 ms (qt.md) and 4.4 ms (this check) for 20,000 lines.
  The disk write and `fsync` time is **not measured yet** (see the
  [architecture](../03-architecture.md#11-open-questions)).

## Performance budget

| What | Target | Evidence so far |
|------|--------|-----------------|
| Keystroke handling (key press → highlighter → repaint scheduled) | **< 16 ms** on a 20,000-line note | `QPlainTextEdit` + highlighter: median 0.18–0.22 ms, max 0.98 ms (qt.md §3, PyQt5) |
| Open a note | **< 500 ms** for 20,000 lines | 266–276 ms with highlighter (qt.md §3) |
| Per-keystroke work | **Never walks the whole document** | Highlighter: 1 call per changed line (verified). Outline/links: debounced, not per keystroke |
| Gutter repaint | Proportional to **visible** lines only | Code Editor pattern starts at `firstVisibleBlock()` |
| Fence opened near the top | One re-highlight pass over the rest of the note, rarely | 990 `highlightBlock` calls for 1,000 lines (verified). The time for 20,000 lines is **not measured** |
| Save | Off the keystroke path (debounced 1 s); text extraction a few ms | `toPlainText` ≈ 1–4.4 ms for 20,000 lines; write + `fsync` **not measured** |

All numbers were measured with PyQt5 / Qt 5.15.2. Re-measure on PySide6 in M4.

## Acceptance criteria

**M4: editor shell**

- [ ] Opening a vault note shows its text exactly. Saving it unchanged produces a byte-identical
      file (test with a note containing tabs, trailing spaces, Korean text and emoji).
- [ ] The highlighter styles headings H1–H6 by size, bold, italic, `==highlight==`, inline code,
      fenced code with a language label, `[[links]]`, `#tags` and tasks, as in the table above.
- [ ] `# not a heading` inside a fenced code block is **not** styled as a heading. `#1984` is not
      styled as a tag.
- [ ] Highlighting creates no undo steps and doesn't mark the note modified. A test opens a note
      and asserts `isUndoAvailable()` is `False` and `isModified()` is `False`.
- [ ] Typing marks the tab modified. About 1 s after typing stops, the file on disk has the new text
      and the mark is cleared.
- [ ] `Ctrl+S` saves immediately. Closing the tab with a pending change saves first.
- [ ] Saving writes `\n` line endings on Windows. A test reads the file as bytes and finds no `\r\n`.
- [ ] A failed save (for example the file made read-only) shows a status bar message, keeps the
      modified mark, and is **not** swallowed. The original file is still intact.
- [ ] An unmodified note is not rewritten. Its modification time doesn't change when the timer would
      have fired.
- [ ] `Ctrl+=` / `Ctrl+-` change the editor font size, headings scale with it, and Reset zoom
      restores the default.
- [ ] A Tab character is as wide as 4 spaces, also after zooming.
- [ ] A 20,000-line note opens in under 500 ms, and the median keystroke stays under 16 ms. Measure
      with a script like qt.md's benchmark, after layout has finished.

**M5: keyboard-first editing**

- [ ] `Ctrl+2` on `my idea` gives `## my idea`, a second `Ctrl+2` gives `my idea`, and `Ctrl+1` on
      `### x` gives `# x`.
- [ ] `Ctrl+0` on a heading gives body text. On body text it changes nothing and adds no undo step.
- [ ] `Alt+Shift+Right` on `## a` gives `### a`. `Alt+Shift+Left` on `# a` leaves it as `# a`.
- [ ] With three lines selected (`a`, `## b`, `c`), `Ctrl+2` makes all three `##`. A second `Ctrl+2`
      makes all three body text. Blank lines in the selection stay blank.
- [ ] A heading command on a line inside a code fence changes nothing.
- [ ] After any heading command, the caret is on the same content character as before. A selection
      still covers the same words.
- [ ] Each heading, formatting, checkbox, code block and replace-all command is undone by **one**
      `Ctrl+Z`.
- [ ] `Ctrl+B` on selected `word` gives `**word**` with `word` still selected. `Ctrl+B` again gives
      `word`. `Ctrl+B` with no selection gives `**|**`. A second `Ctrl+B` removes it.
- [ ] `Ctrl+I` on selected `**word**` gives `***word***`.
- [ ] `Ctrl+E` on a selection containing a backtick produces valid inline code.
- [ ] `Ctrl+K` with no selection gives `[[|]]`. With `Note` selected it gives `[[Note]]`.
- [ ] `Ctrl+Enter` cycles `x` → `- [ ] x` → `- [x] x` → `- [ ] x`, keeping indentation. The numpad
      Enter key works too.
- [ ] Typing `don't` produces `don't`. Typing `(` before a space produces `()` with the caret
      between. Typing `)` there moves over the closer. Typing `)` next to a closer you typed
      yourself inserts a new `)`.
- [ ] Backspace right after an auto-inserted `(` removes both characters. Inside `don'|` it removes
      only the `'`.
- [ ] Find: `Ctrl+F`, type `apple`, Enter selects the next match. A search with no match leaves the
      caret where it was.
- [ ] Replace all of `b` with `X` in a note containing `abc <body>` gives `aXc <Xody>` and reports 2.
      One `Ctrl+Z` restores the original. Replacing `a` with `aa` terminates.
- [ ] Replace with "match case" off replaces `Hello` when searching `hello`.
- [ ] `Ctrl+L` shows line numbers. With line numbers on, typing at the end of a 20,000-line note
      stays within the keystroke budget.
- [ ] Every editor command is disabled, not crashing, when the current tab isn't a note.

## Out of scope

- Hiding Markdown markers as you type ("live preview"). This would need custom work and is
  **not verified** as feasible (qt.md §3). It may come much later.
- Inline image rendering for `![[image.png]]`. It is a possible later feature (ADR 0002).
- Rich tables, text colours, font families, underline.
- A separate rendered-preview pane.
- Spell checking.
- Emphasis styling that spans several lines.
- Setext headings (a line underlined with `===` or `---`). Only `#` headings are styled and created.
- Multi-cursor editing.
- Link autocompletion and following links (M8, [links & backlinks spec](links-and-backlinks.md)).
- Section folding (stretch goal in the [outline spec](outline-sidebar.md#stretch-section-folding)).
- Clicking a checkbox with the mouse to toggle it. Possible later; `pad.py`'s version had a
  click-target bug ([checkbox-click-adjacent](../known-issues.md#checkbox-click-adjacent)).

## Open questions

1. **Inline formatting on multi-line selections:** keep v1's "do nothing", or wrap each line
   separately as some editors do?
2. **Save on focus loss** (when you switch to another app)? It is cheap and safe, because unchanged
   notes are skipped. Recommended yes, but this is the owner's call.
3. **`toPlainText()` or `toRawText()`** for saving? This decides whether no-break spaces survive.
   Decide in M4 after re-checking on PySide6.
4. **Strike-through for done tasks:** yes or dim only?
5. **Selection plus `Ctrl+K` when the selection is a URL:** make `[text](url)`? Not planned yet.
6. **Exact heading sizes per level:** set in `theme.py` during M4. A proposed starting point is
   H1 = base × 1.6 down to H6 = base × 1.0, but this is not decided.
