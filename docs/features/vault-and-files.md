# Vault and files

## Summary

A **vault** is a normal folder that holds all your notes as Markdown (`.md`) files. sojunote reads
and writes those files directly. Nothing about a note lives anywhere else. This spec covers:

- choosing a vault
- how files are named, encoded and saved
- noticing when another program changes a file
- the three ways to move around a vault: the file panel, the quick switcher and the command palette
- creating, renaming and deleting notes
- importing old `pad.py` notes

The decision to use a vault is recorded in [ADR 0001](../decisions/0001-markdown-vault.md). Terms
are defined in the [glossary](../glossary.md), and every key mentioned here comes from
[keybindings.md](../keybindings.md).

## Milestone(s)

| Milestone | What this spec asks for in it |
|-----------|-------------------------------|
| **M2** Vault core | The `Vault` class in `sojunote/core/vault.py`: listing, reading, writing, atomic save, naming rules, errors. Pure Python, no Qt, fully unit-tested. |
| **M4** New editor shell | Opening and saving one vault note through `Vault`. Choosing a vault on first run. |
| **M7** Vault navigation | File panel, quick switcher, command palette, create/rename/delete, external-change watching, legacy `.html` import. |

M7 is large. If it runs past three weeks, split it into **M7a** (file panel, quick switcher,
create/rename/delete) and **M7b** (command palette, file watching, legacy import).

## User stories

- As the owner, I open sojunote and see my notes straight away, without a Save dialog.
- I press Ctrl+O, type three letters of a note's name, press Enter, and I'm in that note.
- I press Ctrl+P, type "zoom", and find "Reset zoom" even though it has no key.
- I edit a note in another editor (or in Obsidian) while sojunote is open, and sojunote shows the new text
  instead of overwriting it.
- I delete a note by mistake and get it back from the Windows Recycle Bin.
- I bring my old `pad.py` `.html` notes into the vault and get a list of what formatting couldn't come
  across.

## Behaviour

### 1. Choosing a vault (first run)

1. On start, sojunote reads the vault path from its settings file. That file lives in the per-user
   config folder, **outside** the vault (see [architecture](../03-architecture.md) and ADR 0004).
2. If there is no saved path, or the folder no longer exists, a small welcome window offers:
   - **Open folder as vault…**: pick any existing folder. Existing `.md` files in it become notes.
   - **Create new vault…**: pick a parent folder and type a name. sojunote creates the folder.
3. If the saved folder is missing (for example an unplugged drive), the welcome window explains this and
   shows the old path. sojunote never silently creates an empty vault in its place.
4. The chosen path is saved in settings. "Switch vault…" is available later from the command palette.
5. Only one vault is open per window.

### 2. Vault layout

```
MyVault/                      the folder you chose
├── Inbox.md                  notes: any *.md file, at any depth
├── Projects/
│   └── sojunote plan.md
├── attachments/              images and other files that notes embed
│   └── diagram.png
├── Board.canvas              canvas pages (see the canvas spec)
├── Board.strokes.json        freehand ink for Board.canvas (sidecar file)
└── .sojunote/                disposable cache; safe to delete
    └── index.db              search and link cache (see search.md)
```

- A **note** is any file ending in `.md` (case-insensitive) inside the vault, at any folder depth.
- **Ignored**: any file or folder whose name starts with `.`. That covers `.sojunote/`, `.obsidian/`
  and `.git/`. sojunote's own temporary save files also start with `.` (see section 7), so they are
  never listed.
- **Note ID.** Inside the code, a note is identified by its **vault-relative path**, written with `/`
  even on Windows. For example: `Projects/sojunote plan.md`. Links use the same form (see
  [links-and-backlinks.md](links-and-backlinks.md)). A note's **name** (its title) is the file name
  without `.md`.
- Settings (vault path, theme, window size) are **not** stored in the vault. Per-vault state that can be
  lost without harm (such as the recent-notes list) may go in `.sojunote/`.

### 3. Note names and file names

The name you type for a note becomes its file name, so it has to be legal on Windows. It also
shouldn't break `[[links]]`. sojunote checks names when you **create** or **rename** a note. Files that
already break a rule (made by another program) are still listed and can still be opened.

| Rule | Why | Source |
|------|-----|--------|
| No `<` `>` `:` `"` `/` `\` `\|` `?` `*` | Reserved characters on Windows | [Microsoft: Naming Files](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file) |
| No characters with codes 0–31 (control characters) | Not allowed in Windows file names | same |
| No `#` `^` `[` `]`, and no `%%` | "May not work as a link" in Obsidian. `\|` and `:` are already banned above | [Obsidian: Links](https://obsidian.md/help/links) |
| Must not end with a space or a period | Microsoft says the Windows shell doesn't support these names. **Verified on this machine:** creating `"trail. "` silently produced a file called `trail`, so the note's name and file name would no longer match | Microsoft, plus a run on this PC |
| Must not start with `.` | sojunote hides dot-files (section 2) | sojunote rule |
| Must not be a reserved device name: `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `COM¹` `COM²` `COM³`, `LPT1`–`LPT9`, `LPT¹` `LPT²` `LPT³`, with or without an extension (`NUL.md` counts) | Microsoft says not to use them | Microsoft |
| Case-insensitively unique within its folder: `Note` and `note` are the **same** name | Microsoft: "Do not assume case sensitivity… consider the names OSCAR, Oscar, and oscar to be the same". **Verified:** with `Note.md` present, creating `NOTE.md` with mode `"x"` raised `FileExistsError` | Microsoft, plus a run |
| Leading and trailing spaces are trimmed before checking | Prevents invisible differences | sojunote rule |
| Not empty after trimming | | |

Notes on these rules:

- **Reserved names are not rejected consistently.** On this Windows 11 machine (build 26200), Python
  successfully created `CON.md`, `nul.md`, `COM1.txt` and `AUX` in a normal folder. sojunote still refuses
  them, because Microsoft's guidance says not to use them and older Windows versions and other tools
  behave differently.
- **Check case-insensitively everywhere**, including on Linux and macOS, so a vault can move between
  computers without two notes colliding.
- **`os.path.isreserved()`** (new in Python 3.13, Windows only) covers most of these rules. Its docs
  say it only "approximates rules for reserved paths". **Verified gotcha:** `os.path.isreserved("a:b")`
  returned `False`, because `a:` looks like a drive letter. Write sojunote's own check in pure Python
  instead. That keeps it testable on any OS, and it's a good exercise.
- **Path length.** Before Windows 10 version 1607 a full path was limited to 260 characters
  (`MAX_PATH`). Later versions need a registry or Group Policy change to lift it
  ([Microsoft](https://learn.microsoft.com/en-us/windows/win32/fileio/naming-a-file)). sojunote warns
  when a new note's **absolute** path would reach 260 characters. Whether long-path support is enabled
  on this PC is not yet verified.
- When creating a note from the quick switcher, `/` in the typed text means "inside this folder", the
  same as in links (`Projects/Idea` → `Projects/Idea.md`). Each part between slashes is checked by the
  rules above. Folders that don't exist are created.
- An error message names the exact rule that failed: "A note name can't contain `?`", not "Invalid
  name".

### 4. Encoding and line endings

| Aspect | Rule | Evidence |
|--------|------|----------|
| Encoding when reading | UTF-8. A UTF-8 **BOM** (byte-order mark, the invisible bytes `EF BB BF` some Windows tools put at the start of a file) is accepted and removed. Use the `utf-8-sig` codec. | Verified: with plain `utf-8` the text starts with `'﻿---'`, which would break frontmatter detection. With `utf-8-sig` it starts with `'---'`, and files without a BOM read normally. |
| Encoding when writing | UTF-8 **without** a BOM. | |
| Line endings when reading | Any of `\n`, `\r\n`, `\r`. They become `\n` in memory (Python's default "universal newlines"). | Verified: a `\r\n` file read as `'x\ny\n'`. |
| Line endings when writing | Always `\n`. Pass `newline="\n"` to `open()`. | **Verified:** on Windows, `open(p, "w")` turns every `\n` into `\r\n` on disk (`b'a\r\nb\r\n'`). With `newline="\n"` the bytes were `b'a\nb\n'`. `pad.py` writes in the default mode ([pad.py:1596](../../pad.py#L1596)), so legacy `.txt` notes have `\r\n`. |
| Not valid UTF-8 | Don't open the note. Show "`<file>` is not UTF-8 text, so sojunote can't open it safely", and **don't** create an empty tab. | Verified: a cp1252 `café` file raises `UnicodeDecodeError`. `pad.py` leaves an empty tab behind in this case (finding `open-non-utf8-leaves-tab`, [pad.py:1463](../../pad.py#L1463)). Never use `errors="replace"` without telling the user: it turns unreadable bytes into `U+FFFD`, and those bytes are lost when the note is saved. |

A file saved with `\r\n` comes back with `\n` after sojunote saves it. The text is the same; only the
invisible line-ending bytes change. This is intentional.

> **Watch out (affects the editor spec).** The vault writes exactly the string it's given. Verified
> on PyQt5/Qt 5.15.2: `QPlainTextEdit.toPlainText()` changes a no-break space (`U+00A0`) into a
> normal space and a line separator (`U+2028`) into `\n`. `document().toRawText()` keeps the no-break
> space. Whether PySide6/Qt 6 does the same is not yet verified. The editor spec decides which method
> to use.

### 5. Frontmatter (note properties)

**Frontmatter** is an optional block of YAML at the very top of a note, between two `---` lines.
Obsidian calls it *properties*. sojunote reads two properties: `tags` and `aliases`
([Obsidian: Properties](https://obsidian.md/help/properties)).

```markdown
---
tags: [project, idea]
aliases:
  - sojunote roadmap
---
# The note starts here
```

- Frontmatter is only recognised when the **first line** of the file (after any BOM) is exactly `---`.
  It ends at the next line that is exactly `---`.
- sojunote **never rewrites** frontmatter. You edit it as text in the editor, so its formatting and any
  other properties (`cssclasses`, your own) are kept exactly as written.
- After reading:
  - `tags` and `aliases` are turned into lists of strings. A single string becomes a one-item list.
  - Numbers are turned into strings (`1984` → `"1984"`).
  - Anything else (`true`/`false`, empty values, nested maps) is skipped, and the note gets a
    "frontmatter problem" warning.
- If the YAML can't be parsed, the note still opens. Its frontmatter tags and aliases are treated as
  empty, and the warning says why.

**Decision: use PyYAML's `yaml.safe_load`, not a home-made parser.** (Proposed. Record it in the
architecture doc.)

- YAML has several ways to write the same list (flow style `[a, b]`, block style `- a`), plus quoting
  rules. A subset parser would mis-read real Obsidian vaults, and its bugs would be invisible.
- **PyYAML 6.0.3** is on PyPI with a `cp313-win_amd64` wheel, MIT licence, `requires_python >=3.8`
  (verified from the PyPI JSON on 2026-10-28). It is the only new dependency `core/` needs here.
- `safe_load` refuses to build Python objects. Verified: the input
  `!!python/object/apply:os.system ['echo hi']` raised `ConstructorError` instead of running anything.
  Never call `yaml.load` with an unsafe loader on note text, because a note can come from anywhere. The
  PyYAML docs carry the same warning ([PyYAML documentation](https://pyyaml.org/wiki/PyYAMLDocumentation)).

Verified surprises from PyYAML (its docs point to the YAML 1.1 spec, where words like `no` and `on` mean true/false). These are why the normalising step above exists:

| You write | `safe_load` gives |
|-----------|-------------------|
| `tags: [idea, project]` | `['idea', 'project']` |
| `tags: idea` | `'idea'` (a string, not a list) |
| `tags: no` | `False` |
| `aliases: [on, 1984]` | `[True, 1984]` |
| `title: Meeting: notes` | `ScannerError` (a second `:` needs quotes) |
| `date: 2026-10-28` | `datetime.date(2026, 10, 28)` |

### 6. Reading a note

1. The core reads the bytes and decodes them (section 4). It also returns the file's **stat
   fingerprint**: modification time in nanoseconds (`st_mtime_ns`) plus size in bytes.
2. The editor keeps that fingerprint with the open note. Saving (section 7) and file watching
   (section 8) both use it.

### 7. Saving a note (atomic save)

**When** autosave fires is decided by the editor shell (M4). Ctrl+S saves at once. This section defines
**what a save does**.

A save is **atomic**: other programs (and a crash) see either the old file or the new file, never half
of one. The pattern:

1. Build the complete text first. Nothing is written until the text exists. (`pad.py` opens the
   target file before building the content, which can leave a 0-byte file:
   finding `write-truncates-before-content`, [pad.py:1594](../../pad.py#L1594).)
2. **Conflict check.** Stat the target. If its fingerprint differs from the one recorded when the note
   was read or last saved, another program changed it. **Don't overwrite.** Raise a conflict error so
   the UI can ask (section 8).
3. Create a temporary file **in the same folder** with `tempfile.mkstemp(dir=folder, prefix=".",
   suffix=".tmp")`. Same folder means same drive, which `os.replace` needs. The leading `.` hides it
   from listings and the watcher.
4. Write the text (UTF-8, `newline="\n"`), then call `f.flush()` and `os.fsync(f.fileno())` so the
   bytes reach the disk.
5. Call `os.replace(tmp, target)`.
6. If anything fails, delete the temp file and raise an error. **Don't** mark the note saved.
7. On success, record the new fingerprint and mark the note unmodified.

What is and isn't guaranteed:

- The Python docs say a successful `os.replace` "will be an atomic operation (this is a POSIX
  requirement)" ([os.replace](https://docs.python.org/3/library/os.html#os.replace)). They make **no**
  such promise for Windows, where CPython calls `MoveFileExW(…, MOVEFILE_REPLACE_EXISTING)`. Treat it as
  **atomic on Linux/macOS and best effort on Windows**.
- Don't use `os.rename` to replace a file. On Windows it raises `FileExistsError` when the target exists
  (verified).
- **Verified Windows gotcha:** `os.replace` failed with `PermissionError [WinError 5] Access is denied`
  while the target was open for reading by another `open()` handle. After that handle closed, it
  worked. Antivirus, OneDrive sync or another editor could hold the file the same way. That they do is
  likely but not yet verified. The fix: retry a few times with a short pause (proposal: 3 tries, 100 ms
  apart), then give up with a clear error.
- The repo, and possibly the vault, live inside OneDrive. How OneDrive sync interacts with
  temp-file-and-replace is **not yet verified**. Test it in M2 with a real OneDrive folder and write the
  result here.

Errors are **raised, never swallowed** (vision principle 4). The core raises a `VaultError` subclass
with a human-readable message. The UI shows it, and the note stays marked as modified. A tab or window
must never close after a failed save. `pad.py` gets this wrong in three places:
`save-returns-true-on-failure`, `closeevent-order-and-ignored-save` and `autosave-silent-except`
([pad.py:1052](../../pad.py#L1052), [pad.py:1567](../../pad.py#L1567),
[pad.py:1823](../../pad.py#L1823)).

If sojunote crashes between steps 3 and 5, a `.something.tmp` file can be left behind. It is hidden
from the file panel. A "Clean up leftover temp files" command can list and remove them.

### 8. Noticing external changes (M7)

Another program can change a vault file at any time: another editor, Obsidian, git, a sync tool, or the
AI tools in M12. sojunote watches the vault with Qt's `QFileSystemWatcher`.

Facts measured on this Windows machine during research (PyQt5 5.15.11, a local temp folder, not OneDrive):

| Fact | Consequence for the design |
|------|----------------------------|
| Watching a folder is **not recursive**: creating `sub/c.md` gave no signal | Add **every** vault folder, and add new folders as they appear |
| `directoryChanged` gives the folder, **not the file name** | On that signal, list the folder again and compare with the previous listing |
| After an atomic replace, `fileChanged` fired and the file **stayed watched** | Good: sojunote's own save style keeps working |
| After a delete, the file is **no longer watched**. A recreated file then gave no signal until it was added again | After every `fileChanged`, check if the path exists. If it does, add it again |
| 20 fast writes gave 9 `fileChanged` signals | Signals are merged and duplicated, so **debounce** them (proposal: 300 ms) |
| sojunote's own saves fire signals too | Ignore a signal when the file's current fingerprint equals the one sojunote just wrote |

What the user sees when a watched note changes on disk:

| Situation | Behaviour |
|-----------|-----------|
| Note is open, **no** unsaved edits | Reload it silently. Keep the cursor on the same line number (or the last line if the file got shorter). |
| Note is open, **with** unsaved edits | Show a bar above the editor: "This note changed on disk." with **Reload** (discard my edits) and **Keep mine** (my next save overwrites the disk version). Autosave pauses for this note until the user chooses. |
| Note is open and the file is **deleted** | Bar: "This note was deleted on disk." The text stays in the tab. Saving recreates the file. |
| Note not open | The file panel, quick switcher, link index and search index update. |

Not yet verified: watcher behaviour inside a OneDrive-synced folder, and how many folders a watcher can
hold on Windows. If watching proves unreliable, a fallback is to re-check fingerprints when the window
regains focus. The `watchdog` package (6.0.0 on PyPI) is another option, but it hasn't been researched.

### 9. File panel (M7)

A collapsible side panel with a tree of the vault. Ctrl+Shift+E shows or hides it.

- Shows folders and notes. `.md` notes are shown by name, without the extension. `.canvas` files get a
  canvas icon. Other files (images in `attachments/`) are shown in a dimmer colour and open in the
  system viewer.
- Sort: folders first, then files, case-insensitive A→Z.
- Click a note to open it (or switch to its tab if already open). The open note is highlighted in the
  tree.
- Right-click menu: New note here, New folder, Rename, Delete, Show in Explorer.
- The tree updates from the watcher (section 8) without collapsing folders the user has expanded.
- Hidden items (section 2) are never shown.

### 10. Quick switcher (Ctrl+O) (M7)

A small popup to open a note by typing part of its name.

- Ctrl+O opens a text box with a list under it. With an empty box, the list shows recently opened
  notes, newest first.
- Each keystroke filters the list with **fuzzy matching**. The letters you type must appear in the name
  **in order**, but not next to each other: `pjm` matches "**P**ro**j**ect **m**eeting".
- Each row shows the note name with the matched letters in bold, and its folder in dim text.
- Up/Down move the selection. Enter opens the selected note. Esc closes without doing anything.
- When nothing matches exactly, the last row is **Create "typed text"**. Selecting it and pressing Enter
  creates the note (naming rules apply, section 3) and opens it.
- (Stretch) Aliases from frontmatter are matched too. The row shows "alias → Real note".

**Ranking (the algorithm idea, a learning exercise).** Write `fuzzy_score(query, name)` in `core/` that
returns `None` when the query isn't a subsequence of the name, and a number otherwise (higher is
better). The ingredients:

- Compare lower-case versions, so case doesn't stop a match.
- Walk the name from left to right, finding each query letter in turn. If one is missing, return `None`.
- Add points when a matched letter **directly follows** the previous match (consecutive letters).
- Add points when a match is at the **start of a word** (position 0, or after a space, `-`, `_` or
  `/`).
- Subtract a little for each skipped letter (gaps).
- Break ties by most recently opened, then by shorter name.

Greedy left-to-right matching doesn't always find the best-scoring alignment. Finding it is a classic
dynamic-programming upgrade, worth doing only if results feel wrong. Write pytest cases first, for
example: "`pjm` ranks *Project meeting* above *pajama*", and "an exact name ranks first".

### 11. Command palette (Ctrl+P) (M7)

Same popup style as the quick switcher, but it lists **commands** instead of notes.

- Every command in the keymap registry (`ui/keymap.py`) appears with its name and its key, for example
  "Toggle outline panel   Ctrl+Shift+O". Commands with no key also appear: Reset zoom, Switch
  vault…, Import pad.py notes…, Rebuild search index, Clean up leftover temp files.
- It uses the same `fuzzy_score` function. Enter runs the command; Esc closes.
- The palette reads the registry, so a new command shows up without any palette code changing.

> **Key conflict flag.** On Windows, Ctrl+P conventionally means *Print*, and Ctrl+O means *Open
> file*. sojunote follows Obsidian instead (Ctrl+P palette, Ctrl+O quick switcher). The new app has no
> Print command yet. If printing is added, it goes in the command palette, not on Ctrl+P. The
> keybindings doc is the place to change this if the owner disagrees.

### 12. Create, rename, delete (M7)

**Create**

- Ctrl+N creates a note named `Untitled` in the vault root and opens it. If that name is taken, it
  uses `Untitled 1`, `Untitled 2`, … (the first free name, compared case-insensitively).
- Create the file with mode `"x"` (exclusive create). It fails with `FileExistsError` if the name
  appeared in the meantime, instead of overwriting.
- Ctrl+Shift+N (new canvas) is specified in the canvas spec.

**Rename**

- From the file panel, the command palette ("Rename note…") or the editor tab's right-click menu.
- The new name must pass section 3. A case-only rename (`note` → `Note`) is allowed. Verified on
  Windows: `os.rename("note.md", "Note.md")` works.
- If another file already has the new name (case-insensitively), refuse: "A note called X already
  exists." Check this yourself before renaming. On Windows `os.rename` raises `FileExistsError` when the
  target exists (verified), but **on Linux/macOS it silently replaces the target**
  ([os.rename](https://docs.python.org/3/library/os.html#os.rename)).
- Open tabs of the renamed note keep working and show the new name.
- Updating `[[links]]` that point at the old name is a separate, riskier feature: see
  [links-and-backlinks.md](links-and-backlinks.md) (M8 stretch).

**Delete**

- Ask first: "Move *Note name* to the Recycle Bin?" From M8 on, add "3 notes link to it" when it has
  backlinks.
- **The note goes to the Recycle Bin, never straight to permanent deletion** (vision principle
  "never lose a word").
- **Decision (proposed): use the `send2trash` package in `core/`.**
  - Version 2.1.0 on PyPI, BSD-3-Clause, a pure-Python `py3-none-any` wheel, `requires_python >=3.8`
    (verified from the PyPI JSON).
  - Its entry point is `send2trash.send2trash(paths)` (verified by importing the wheel). It also has a
    `TrashPermissionError` exception.
  - The alternative is Qt's `QFile.moveToTrash()`. It exists in PyQt5 5.15 (verified with `hasattr`),
    and the Qt docs say it uses the Windows API to do the trashing
    ([QFile](https://doc.qt.io/qt-6/qfile.html)). But `core/` must not import Qt (ADR 0004), and the
    MCP server in M12 uses `core/` without Qt. One trash function in `core/` serves both.
- If moving to the Recycle Bin fails (for example on some network drives), show the error and keep the
  file. Permanent deletion needs a second, explicit "Delete permanently" choice. How `send2trash`
  behaves on such drives is not yet verified.
- Open tabs of a deleted note show the "deleted on disk" bar (section 8).

### 13. Importing legacy `pad.py` notes (M7)

`pad.py` saves notes as Qt rich-text `.html` or as `.txt`. The command palette's **Import pad.py
notes…** turns them into vault notes, once.

- Pick files or a folder. Source files are **only read, never changed or deleted**.
- `.txt` → `.md` with the same name. Line endings become `\n` (section 4).
- `.html` → converted to Markdown (below), saved as `<name>.md`. Name clashes get `<name> 1.md`.
- Images embedded as base64 `data:` URIs (that's how [pad.py:1748](../../pad.py#L1748) stores them) are
  written out to `attachments/<note name> <n>.png` and linked from the note.
- When finished, sojunote writes a note called `Import report <date>.md`. It lists every file imported
  and, for each one, what couldn't come across. You can then fix those notes by hand.
- Legacy `.canvas` files are converted separately (canvas spec, M11).

**Why not just `QTextDocument.setHtml()` then `toMarkdown()`?** It was tested on a note built with
`pad.py`'s own formatting functions, on the native Windows platform (Qt 5.15.2, GitHub dialect).
Verified results:

| `pad.py` content | What `toMarkdown()` produced | Problem |
|------------------|------------------------------|---------|
| Heading (`set_heading`: 22pt bold text, [pad.py:1771](../../pad.py#L1771)) | `**Big Title**` | Not a heading: `pad.py` headings are only font size, so `headingLevel()` is 0 |
| Bold, italic | `**bold words**`, `*italic words*` | OK |
| Underline | `_underlined_` | Reads back as *italic* |
| Text colour, highlight colour | plain text | Lost |
| `☐ open task` / `☑ done task` | unchanged | Not converted to `- [ ]` / `- [x]` |
| Code block (each line is its own paragraph in `pad.py`) | A blank line inserted between **every** code line | Code changes shape |
| A line typed as `# literal hash line and 2*3*4` | Written unchanged | `toMarkdown` escapes nothing, so it becomes a real heading on reload |
| `[[Wiki Link]]` typed as text | kept | OK |
| Hyperlink | `[a link](https://example.com)` | OK |
| Embedded image | `![image](data:image/png;base64,…)` | Whole image inlined as text in the note |
| Empty 2×2 table | three lines of `\|\|\|` with no header separator row | Not a valid table |

Other losses measured during research (Markdown round-trip tests on Qt 5.15.2): font family and size, image width/height, and tables that
Qt can't re-read from its own output.

**Recommendation:** write the importer as a **walk over the document**. Load the HTML into a
`QTextDocument`, loop over its blocks (paragraphs), and inside each block loop over its fragments (runs
of text with one format). Decide the Markdown for each one yourself:

- font size 22 / 17 / 13 and bold → `#` / `##` / `###`. Those are `pad.py`'s three heading sizes,
  [pad.py:1274](../../pad.py#L1274).
- `☐` / `☑` at the start of a line → `- [ ]` / `- [x]`
- fence lines and the code lines between them → kept with single newlines
- bold/italic fragments → `**…**` / `*…*`
- anything else with formatting (colour, underline, font) → plain text, plus a line in the report

This needs Qt, so it lives in `ui/` (or a one-off script), not `core/`. The `pad.py` results above
come from PyQt5. Whether PySide6/Qt 6 reads the same HTML identically is **not yet verified**. Run
the importer tests against real legacy notes.

## Keybindings

From [keybindings.md](../keybindings.md). Each key is bound once, in `ui/keymap.py`.

| Key | Action |
|-----|--------|
| Ctrl+N | New note (`Untitled`, `Untitled 1`, …) |
| Ctrl+Shift+N | New canvas (canvas spec) |
| Ctrl+O | Quick switcher |
| Ctrl+P | Command palette |
| Ctrl+S | Save now |
| Ctrl+W | Close tab (never closes after a failed save) |
| Ctrl+Shift+E | Toggle file panel |
| Ctrl+Q | Quit (saves first; stops if a save fails) |

Inside the quick switcher and the command palette: Up/Down, Enter, Esc. These are widget-local keys,
not global shortcuts.

Commands with **no** key (command palette only): Switch vault…, Rename note…, Delete note…, Import
pad.py notes…, Clean up leftover temp files, Show in Explorer.

## Data & formats

| Thing | Format | Where |
|-------|--------|-------|
| Note | UTF-8 text, no BOM, `\n` line endings, optional YAML frontmatter | `<vault>/**/*.md` |
| Attachment | Original file bytes | `<vault>/attachments/` |
| Note ID | Vault-relative path with `/`, e.g. `Projects/Plan.md` | In memory, in `index.db`, in links |
| Stat fingerprint | `(st_mtime_ns, st_size)` | In memory, per open note |
| Settings | JSON: vault path, recent vaults, theme, window geometry | Per-user config folder (owned by `core/settings.py`) |
| Per-vault disposable state | e.g. recent notes list | `<vault>/.sojunote/` |
| Temporary save file | `.<random>.tmp` | Same folder as the note, gone after `os.replace` |

## Implementation notes

**`core/vault.py` shape (M2).** These are signatures to aim for, not code to copy. Fill in the bodies
yourself and test each one.

```python
class Vault:
    def __init__(self, root: Path): ...
    def list_notes(self) -> list[str]: ...                   # vault-relative IDs
    def read(self, note_id: str) -> tuple[str, Fingerprint]: ...
    def write(self, note_id: str, text: str, expected: Fingerprint | None) -> Fingerprint: ...
    def create(self, name: str, folder: str = "") -> str: ...
    def rename(self, note_id: str, new_name: str) -> str: ...
    def trash(self, note_id: str) -> None: ...

def check_note_name(name: str) -> list[str]: ...           # [] means OK, else human messages
```

- **Use `pathlib.Path` for disk paths and plain `str` with `/` for note IDs.** Convert in one place.
  `PurePosixPath` helps with the `/` form.
- **Exceptions.** Define a small family, for example `VaultError` → `InvalidNoteName`, `NoteExists`,
  `SaveConflict`, `SaveFailed`. Don't call one `NameError`: that's a Python built-in.
- **Atomic save APIs:** `tempfile.mkstemp`, `os.fdopen`, `os.fsync`, `os.replace`
  ([os docs](https://docs.python.org/3/library/os.html#os.replace)). Remember that `mkstemp` returns an
  open OS-level file descriptor plus a path. Close it (or wrap it with `os.fdopen`) before
  `os.replace`, or Windows will refuse the replace.
- **Testing atomic save.** Use pytest's `tmp_path` fixture. Test that the temp file is gone after
  success **and** after a failure. Simulate failure by making `os.replace` raise (pytest's
  `monkeypatch`). Test the conflict check by changing the file between read and write.
- **Listing.** `os.walk` or `Path.rglob("*.md")`. Prune dot-folders while walking, so `.git` is never
  entered.
- **Watcher (M7, `ui/`).** `QFileSystemWatcher.addPath`, `.files()`, `.directories()`, signals
  `fileChanged(str)` and `directoryChanged(str)`
  ([Qt docs](https://doc.qt.io/qt-6/qfilesystemwatcher.html)). Debounce with a single-shot `QTimer`
  restarted on each signal. The behaviour table in section 8 was measured with PyQt5. PySide6 wraps
  the same Qt class, but its behaviour on Qt 6 is not yet verified.
- **Opening order.** Read the file **first**, and create the tab only if the read succeeded.
- **Fuzzy matching** lives in `core/` (pure Python), so it can be tested without Qt.
- **Importer** lives in `ui/` or a script, because it needs `QTextDocument`. Relevant APIs:
  `QTextDocument.setHtml`, `QTextDocument.begin()`/`.end()` or `firstBlock()`/`.next()`,
  `QTextBlock.begin()` (fragment iterator), `QTextFragment.text()`, `.charFormat()`,
  `QTextCharFormat.fontWeight()`, `.fontItalic()`, `.fontPointSize()`, `.isImageFormat()`.

## Performance budget

| Operation | Budget | Evidence |
|-----------|--------|----------|
| List a 5,000-note vault (walk + stat) | < 500 ms, off the UI thread if it gets close | Measured 355 ms for 5,000 notes in 20 folders (local temp folder, not OneDrive) |
| Read **every** note's text at startup | Don't do it on the UI thread | Measured 4.0 s to read 5,000 × 2 KB files (one cold run; antivirus may have contributed). Use the cache in `.sojunote/index.db` and re-read only changed files (search spec). |
| Open one 20,000-line note | < 500 ms total (shared budget with the editor) | Reading is a tiny part. Editor load measured ~230–280 ms in the research benchmark (QPlainTextEdit, 20,000 lines) |
| Save one note | < 50 ms typical | Not yet measured. Measure in M2 (fsync cost varies by disk). |
| Quick switcher filter per keystroke | < 16 ms for 5,000 names | A simple pure-Python subsequence scorer took 2–3.5 ms over 5,000 names (scratch benchmark) |
| Watcher signal handling | Debounced (~300 ms), never walks the whole vault per signal | Design rule from section 8 |

## Acceptance criteria

**M2 (core, all tested with pytest, no Qt imported)**

- [ ] `check_note_name` rejects each Windows reserved character, control characters, `# ^ [ ] %%`, a
      trailing space or period, a leading `.`, `CON`, `con.md`, `NUL.txt`, `COM¹` and `LPT9`, and
      accepts `Café plan 2026`.
- [ ] Creating `note` when `Note.md` exists raises `NoteExists`, on every OS.
- [ ] `read` accepts files with and without a UTF-8 BOM and returns text without `﻿`.
- [ ] `read` of a `\r\n` file returns `\n` only. `write` produces bytes containing no `\r`.
- [ ] `read` of a cp1252 file raises a `VaultError` whose message names the file.
- [ ] After `write`, the folder contains no `.tmp` file, both on success and when `os.replace` is
      made to fail.
- [ ] `write` with a stale fingerprint raises `SaveConflict` and leaves the disk file unchanged.
- [ ] `write` retries on `PermissionError` and finally raises `SaveFailed` with a readable message.
- [ ] `list_notes` skips `.sojunote/`, `.git/`, `.obsidian/` and temp files, and returns `/`-separated
      IDs.
- [ ] Frontmatter: `tags: idea` → `["idea"]`; `aliases: [on, 1984]` → `["1984"]` plus a warning; bad
      YAML → no tags plus a warning; the note text is never modified.
- [ ] A test fails if any module under `sojunote/core/` imports `PySide6` or `PyQt5`.

**M4**

- [ ] First run with no settings shows the welcome window. After choosing a folder, the next start
      opens it directly.
- [ ] A missing vault folder is reported, not recreated.
- [ ] A failed save (e.g. read-only file) shows an error, keeps the "modified" marker, and Ctrl+W /
      Ctrl+Q don't discard the text.

**M7**

- [ ] File panel shows the vault tree, sorted folders-first, and Ctrl+Shift+E toggles it.
- [ ] Ctrl+O → typing `pjm` lists "Project meeting" above unrelated names. Enter opens it. Esc closes.
- [ ] Typing a new name in the quick switcher and choosing **Create** makes and opens the note.
      `Projects/Idea` creates it inside `Projects/`.
- [ ] Ctrl+P lists every keymap command with its key, plus the key-less commands.
- [ ] Ctrl+N twice makes `Untitled.md` then `Untitled 1.md`.
- [ ] Rename refuses an existing name and allows a case-only change.
- [ ] Delete moves the file to the Recycle Bin (check it's there and can be restored).
- [ ] Changing an open, unmodified note in another editor reloads it within ~1 s. Changing an open,
      **modified** note shows the "changed on disk" bar and doesn't overwrite either version.
- [ ] Creating a file in a **new subfolder** from outside sojunote makes it appear in the file panel.
- [ ] Saving inside sojunote does **not** trigger the "changed on disk" bar.
- [ ] Importing a legacy `.html` note gives `#` headings for 22/17/13pt text, `- [ ]` tasks, code blocks
      without inserted blank lines, images in `attachments/`, and an import report listing lost
      colours and underlines. The source file is unchanged.

## Out of scope

- Several vaults open at once, or vaults inside vaults.
- Drag-and-drop moving in the file panel (possible stretch for M7).
- Encrypted notes, file locking between several sojunote instances.
- Writing or editing frontmatter through a properties UI (you edit it as text).
- Non-UTF-8 encodings (they're refused, not converted).
- Version history. The Recycle Bin and your own backups or git cover this for now.

## Open questions

1. **OneDrive.** Does temp-file + `os.replace` inside a OneDrive folder cause sync conflicts, "file in
   use" errors, or duplicate files? This needs a real test in M2. Not yet verified.
2. **Autosave timing**, and whether "Keep mine" after an external change should save at once or wait
   for the next autosave. Owned by the editor spec, but it touches section 8.
3. **No-break spaces.** Should the editor save with `toPlainText()` (loses `U+00A0`, verified) or a
   raw-text method? See the note in section 4.
4. **Unicode normalisation.** `é` can be stored as one character or as two (e + accent). Should name
   checks and the quick switcher normalise names (`unicodedata.normalize("NFC", …)`)? Not yet
   investigated.
5. **Where Ctrl+N puts new notes.** The vault root, or a configurable "new notes" folder (Obsidian has
   such a setting; its details are not verified here)?
6. **Watcher scale.** Is there a practical limit on how many folders `QFileSystemWatcher` can watch on
   Windows? Not yet verified.
7. Should sojunote add `.sojunote/` to a `.gitignore` when the vault is a git repo, or only document it?
