# Links and backlinks

## Summary

You link two notes by typing `[[Other note]]`. sojunote finds every link in every note and keeps a
**link index**: for each note, which notes it links **to** (outgoing links) and which notes link **to
it** (**backlinks**). From that index come Ctrl+Click link following, the backlinks panel, the list of
**unresolved links** (links to notes that don't exist yet), the graph view (M10), and the AI tools
(M12).

Links use the Obsidian **wikilink** form, so a sojunote vault also works in Obsidian
([ADR 0001](../decisions/0001-markdown-vault.md)). Notes, note IDs and naming rules are defined in
[vault-and-files.md](vault-and-files.md). Terms are in the [glossary](../glossary.md).

## Milestone(s)

| Milestone | What this spec asks for in it |
|-----------|-------------------------------|
| **M3** Markdown parsing core | `core/markdown.py`: find wikilinks and tags in a note's text, skipping code. Pure Python and tested. |
| **M8** Links & backlinks | `core/links.py` (`LinkIndex`): resolution, incremental updates. In `ui/`: Ctrl+Click follow/create, Ctrl+K, backlinks panel, unresolved links. Stretch: rename updates links. |
| M10 Graph view | Reads the `LinkIndex` (specified in the graph spec). |

## User stories

- I type `[[Meeting notes]]` and Ctrl+Click it. The note opens, or is created if it doesn't exist yet.
- I open a note and the backlinks panel shows every note that mentions it, with the sentence around
  each mention.
- I see a list of links I wrote to notes I haven't created yet, so I can fill the gaps.
- I rename a note and choose to update every link to it, after seeing exactly what will change.

## Behaviour

### 1. Supported syntax

| Syntax | Meaning | Counts as a link in the index and graph? |
|--------|---------|-------------------------------|
| `[[Note]]` | Link to the note named "Note" | Yes |
| `[[Note\|shown text]]` | Same link. "shown text" is the **alias** (display text) | Yes |
| `[[Note#Heading]]` | Link to a heading inside "Note" | Yes (to "Note") |
| `[[Note#Heading\|shown text]]` | Heading link with display text | Yes |
| `[[#Local heading]]` | Heading in the **same** note | No. It's a jump, not an edge |
| `[[Folder/Note]]` | Link by path from the vault root, always with `/` | Yes |
| `![[Note]]`, `![[image.png]]` | **Embed**: show the target inside this note. sojunote doesn't render embeds yet (ADR 0002), so they are shown as text | Yes |
| `[[Note#^block-id]]` | Link to a block in Obsidian. sojunote treats it as a link to "Note" and ignores the block part | Yes (to "Note") |
| `#tag`, `#nested/tag` | A **tag**. Not a link, but parsed by the same code | No (tags are a separate index) |

Sources: [Obsidian: Links](https://obsidian.md/help/links), [Embeds](https://obsidian.md/help/embeds),
[Tags](https://obsidian.md/help/tags).

Tag rules, from Obsidian's docs:

- letters, numbers, `_`, `-`, `/` and Unicode are allowed
- at least one character must be a non-digit, so `#1984` is not a tag but `#y1984` is
- `/` nests tags (`#inbox/to-read`)
- tags are case-insensitive

Tags can also come from frontmatter (`tags:`, see [vault-and-files.md](vault-and-files.md) §5). A
note's tags are the union of both.

### 2. Where links are *not* found

Text inside code is not Markdown, so links and tags there are ignored:

- **Fenced code blocks.** A fence opens with a line that starts with up to 3 spaces and then ```` ``` ````
  or `~~~` (3 or more). It closes with a line of the **same** character, **at least as long** as the
  opening fence, and nothing else on the line. Everything between is skipped.
- **Inline code** such as `` `[[NotALink]]` `` and ``` ``a ` [[AlsoNot]]`` ```.
- **Frontmatter.** It is parsed as YAML separately.

Known gaps in the current parser, **verified by running it**. A link or tag *is* still found in these
cases:

| Input | Found | Status |
|-------|-------|--------|
| `%%[[InComment]]%%` (Obsidian comment) | link `InComment` | Gap. How Obsidian treats it is not verified |
| a line indented 4 spaces (`    [[IndentedCode]]`), a Markdown "indented code block" | link `IndentedCode` | Gap |
| an inline code span that crosses lines (`` `a⏎[[X]]⏎b` ``) | link `X` | Gap |
| `[x](#anchor)` (a normal Markdown link to a heading) | tag `anchor` | **Bug.** Add a test and fix it |
| `#tag/` (trailing slash) | tag `tag/` | Probably wrong. Strip a trailing `/` |
| `[[foo⏎bar]]` (a link across a line break) | link `foo⏎bar` | **Fix:** add `\n` to the excluded characters (see Implementation notes; verified to work) |

Start with the simple rules above, and turn each gap into a test when you decide how it should behave.

### 3. Turning link text into a target (normalising)

Before resolving, the target part of `[[…]]` is cleaned:

1. Trim spaces at both ends: `[[ spaced name ]]` → `spaced name` (the parser already does this,
   verified).
2. Drop a trailing `.md`: `[[Note.md]]` → `Note`.
3. Turn `\` into `/`.
4. Compare case-insensitively (Windows file names are case-insensitive; see the vault spec, §3).

### 4. Resolution rules (which note does a link point to?)

Resolve each normalised target in this order. Stop at the first rule that applies.

| # | Rule | Result |
|---|------|--------|
| 1 | Target is empty (`[[#Heading]]`) | The same note |
| 2 | Target contains `/` | Exact vault-relative path (case-insensitive), plus `.md` if no extension. One match → resolved. No match → **unresolved**. |
| 3 | Exactly **one** note in the vault has this name (file name without `.md`, case-insensitive), in any folder | Resolved to that note |
| 4 | **More than one** note has this name | **Ambiguous** (see below) |
| 5 | Target has an extension other than `.md` (`diagram.png`, `Board.canvas`) | Same as rules 2–4, but against **all** vault files, not just notes |
| 6 | (Stretch) Exactly one note lists this text in its frontmatter `aliases` | Resolved to that note |
| 7 | Nothing matched | **Unresolved** |

Rules 2 and 3 match Obsidian's "shortest path when possible" link format: a bare name when the file
name is unique, otherwise the full path from the vault root. That description was relayed from the
Obsidian developers in a forum post
([forum](https://forum.obsidian.md/t/settings-new-link-format-what-is-shortest-path-when-possible/6748)),
not the official docs.

**Not verified:**

- **Which note Obsidian picks** when a bare name is ambiguous (rule 4). sojunote doesn't guess. An
  ambiguous link appears in the "unresolved links" list with the label *ambiguous*, and Ctrl+Click asks
  which note you meant. To fix it permanently, write the path: `[[Folder/Note]]`.
- **Whether Obsidian resolves a bare `[[Alias]]`** to the note that lists that alias. Obsidian's
  docs only say that choosing an alias from the suggestion list inserts `[[Real note|Alias]]`. So rule 6
  is a sojunote choice, marked stretch.

**Heading part.** After the note is found, `Heading` in `[[Note#Heading]]` is matched against that
note's headings (from the outline parser, M3), case-insensitively, first match wins. Obsidian writes
subheadings as `[[Note#Top#Sub]]` ([Obsidian: Links](https://obsidian.md/help/links)). sojunote matches
the **last** part. If the heading isn't found, the note opens at the top and the status bar says
"Heading 'X' not found". Block parts (`#^id`) open the note at the top.

### 5. The link index

`LinkIndex` (in `core/links.py`) holds, for the whole vault:

| Field | Type (idea) | Meaning |
|-------|-------------|---------|
| `links_from[source]` | `list[Link]` | Every link found in `source`, in order, with line number and raw text. Used for snippets and re-resolving. |
| `out_links[source]` | `set[note_id]` | Resolved targets of `source` |
| `back_links[target]` | `set[note_id]` | Notes whose links resolve to `target` |
| `unresolved[name]` | `set[note_id]` | Normalised target name → notes that link to it, for targets that don't exist |
| `ambiguous[name]` | `set[note_id]` | Same, for ambiguous targets |
| `tags[tag]` | `set[note_id]` | Lower-cased tag → notes with it |

`out_links` and `back_links` must always mirror each other: if A→B is in one, B←A is in the other.
That's an **invariant** (a rule that is always true). Write a test helper that checks it after every
operation.

Measured: building `out_links`/`back_links` as `defaultdict(set)` for 5,000 notes and about 20,000
links took **8 ms**. No graph library is needed.

**Building at startup.** Parsing is the slow part. 5,000 synthetic notes of about 2 KB each (4 links
per note) took **1.2 s** to parse on this machine, and reading them from disk took about 4 s (see the
vault spec). So:

- build the index **off the UI thread**, and
- (later, with M9) store each note's parsed links in `.sojunote/index.db`, so a restart re-parses only
  notes whose fingerprint changed.

Until the index is ready, the backlinks panel shows "Indexing…" rather than an empty list.

### 6. Keeping the index up to date

| Event | Index work |
|-------|-----------|
| A note is **saved** (by sojunote or detected from outside) | Remove that note's old outgoing edges from `back_links` (and from `unresolved`/`ambiguous`). Parse the new text. Resolve and add. Cost: one note. |
| A note is **created** | Links elsewhere whose target name equals the new name may change: unresolved → resolved, or resolved → ambiguous. Re-resolve **only** those links. Keep a map from lower-cased target name to the notes that use it, so you can find them without scanning the vault. |
| A note is **deleted** | Its own outgoing edges are removed. Links to it become unresolved, or resolved again if a former ambiguity disappears. |
| A note is **renamed** | Treat it as delete of the old name plus create of the new one. Its backlinks become unresolved unless links are updated (§10). |
| Typing in the open note | The open note's outgoing links refresh after **~300 ms** idle (debounced), not on every keystroke. |

### 7. Ctrl+Click to follow a link (M8)

- Hold Ctrl and click inside a `[[…]]` in the editor:
  - **Resolved:** open that note (or switch to its tab) and jump to the heading, if any.
  - **Unresolved:** create the note with that name, then open it. The vault's naming rules apply. If
    the name is illegal (for example it contains `?`), show the reason and create nothing.
    `[[Folder/Name]]` creates `Name.md` inside `Folder/`.
  - **Ambiguous:** show a small menu listing the candidate paths. Choosing one opens it.
  - **Same-note heading** `[[#Heading]]`: jump within the current note.
  - **Embed of a non-note file** (`![[diagram.png]]`): open it with the system's default app.
- Plain clicks (no Ctrl) just move the cursor, as normal.
- Nice to have: while Ctrl is held, the mouse pointer over a link becomes a pointing hand.

### 8. Ctrl+K: insert a link (M8)

- With text selected: wrap it, so `Meeting notes` → `[[Meeting notes]]`.
- With nothing selected: insert `[[]]` and put the cursor between the brackets.
- One Ctrl+Z undoes it.
- Stretch: after `[[` a completion popup lists matching note names, using the quick switcher's
  `fuzzy_score` from the vault spec.

### 9. Backlinks panel (Ctrl+Shift+B) (M8)

A collapsible side panel for the **current** note.

- Header: "Backlinks (N)".
- One group per linking note, sorted by name. Under each, one row per link, showing the **line**
  around the link: trimmed, at most ~120 characters, with the link text emphasised.
- Clicking a row opens that note with the cursor on that line.
- Updates when you switch notes and when the index changes. It never re-reads the whole vault to do
  so.
- A second section, **Unresolved links**, lists the current note's own links that point nowhere, each
  with a **Create** button.

A vault-wide **Unresolved links** view (command palette: "Show unresolved links") lists every missing
target with the number of notes that mention it. Ambiguous targets appear there too, labelled
*ambiguous*. Selecting one shows the notes that link to it.

### 10. Rename updates links (stretch, risky)

Renaming a note leaves every `[[Old name]]` pointing nowhere. This stretch feature offers to fix them.
It changes **other files**, so it has to be careful.

1. After the vault rename succeeds, find every link that resolved to the old note.
2. Show a **preview**: file, line, `before → after`. Example: `[[Old|alias]]` → `[[New|alias]]`.
   Keep the alias, the heading part, the `!` of embeds, and path versus bare-name style. If the new
   bare name is **not unique**, write the path form instead.
3. Nothing changes until you press **Update N links**. Cancel leaves the links broken but listed in
   Unresolved links.
4. Each file is updated through `Vault.write` (atomic, with the conflict check). For a note that is
   open **with unsaved edits**, change the editor's text instead of the file, so no edit is lost.
5. At the end, report "Updated N links in M notes". If some failed, name the files and the reasons.
   The other changes stay.
6. Edit text by the regex match positions from the parse, never by a blind search-and-replace. That
   way `Old` inside other words, code blocks or URLs is never touched. (`pad.py`'s Replace All shows
   what blind replacing does: finding `replace-all-on-html`, [pad.py:603](../../pad.py#L603).)

## Keybindings

From [keybindings.md](../keybindings.md):

| Key | Action |
|-----|--------|
| Ctrl+Click on `[[link]]` | Follow the link (create the note if missing) |
| Ctrl+K | Insert `[[link]]` |
| Ctrl+Shift+B | Toggle the backlinks panel |
| Ctrl+G | Graph view (see the graph spec) |

"Show unresolved links" and "Rename note…" have no key; they are in the command palette (Ctrl+P).

## Data & formats

- Links live **only in the note text**. Nothing is added to the files.
- In memory, a `Link` record could hold:
  - `source` (note ID)
  - `target_raw` (as written)
  - `target_norm` (normalised)
  - `heading`
  - `alias`
  - `is_embed`
  - `line` (0-based line number)
  - `start`, `end` (character offsets in the line)

  A `dataclass` is a good fit.
- Optional cache (with M9): a `links` table in `.sojunote/index.db` (source, target_raw, line, …) so
  startup can skip parsing unchanged notes. Like the rest of `index.db`, it can be deleted and rebuilt
  ([search.md](search.md)).

## Implementation notes

**The tested regexes.** These came from the research phase and were **re-run for this spec on
2026-10-28** (Python 3.13.14): all assertions passed on the sample below. They are reference material
for M3. Write the surrounding functions yourself.

```python
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE_CODE = re.compile(r"(`+)(?:(?!\1).)+?\1")
WIKILINK = re.compile(
    r"(?P<embed>!)?\[\["
    r"(?P<target>[^\[\]|#^]*)"
    r"(?:#(?P<heading>[^\[\]|]*))?"
    r"(?:\|(?P<alias>[^\[\]]*))?"
    r"\]\]")
TAG = re.compile(r"(?<![\w/#])#(?P<tag>[\w/-]*[^\W\d][\w/-]*|[\w/-]*-[\w/-]*)")
```

What each one does:

- `FENCE`: a line that opens or closes a fenced code block. Group 1 is the fence itself, so you can
  compare its character and length.
- `INLINE_CODE`: a run of backticks, then text, then the **same** number of backticks. The `\1` is a
  **backreference**: "the same text group 1 matched".
- `WIKILINK`: an optional `!`, then `[[`, then target, optional `#heading`, optional `|alias`, then
  `]]`. The `(?P<name>…)` parts are **named groups**: read them with `m["target"]`.
- `TAG`: a `#` that does **not** follow a letter, digit, `/` or `#` (that's the `(?<!…)`
  **lookbehind**), then tag characters with at least one non-digit.

**Recommended small change** (verified): add `\n` to the three negated character classes, for example
`[^\[\]|#^\n]`, so a link can't span lines. With that change the sample below still passes and
`[[foo⏎bar]]` no longer matches.

**How the pieces fit** (describe, then write it yourself):

1. Walk the text line by line with a tiny **state machine**: "outside a fence" or "inside a fence
   opened by X".
   - Outside, if `FENCE` matches, remember it and blank the line.
   - Inside, blank every line until a closing fence of the same character and at least the same length.
   - Outside a fence, replace each `INLINE_CODE` match with the **same number of spaces**. Line
     numbers and column positions then stay correct for snippets and Ctrl+Click.
2. Run `WIKILINK.finditer` on the cleaned text.
3. For tags, also blank out the wikilinks before running `TAG`. Otherwise `[[#Local heading]]` yields
   a tag `Local`; the research found and fixed exactly this bug.

**Sample used for the check** (put it in your M3 tests):

````markdown
---
tags:
  - project
---
# Heading one
See [[Note A]] and [[Note B|the B note]] and [[Folder/Note C#Section 2]].
Also [[Note D#Intro|alias text]] and an embed ![[diagram.png]] and ![[Note E#^block1]].
Same-note heading link [[#Local heading]].
Inline code `[[NotALink]]` and ``code with ` [[AlsoNot]]`` stays out.
Tags: #idea #inbox/to-read #y1984 but not #1984, not a heading, url http://x.com/page#frag
```python
x = "[[InsideFence]]"  # #notatag
```
~~~~
[[InsideTilde]]
~~~
still inside because closing fence is shorter
~~~~
After fence [[Note F]].
````

Expected:

- targets, in order: `Note A`, `Note B` (alias `the B note`), `Folder/Note C` (heading `Section 2`),
  `Note D` (heading `Intro`, alias `alias text`), `diagram.png` (embed), `Note E` (embed, heading
  `^block1`), empty target (heading `Local heading`), `Note F`
- tags: `idea`, `inbox/to-read`, `y1984`

The frontmatter `tags:` list is **not** found by `TAG`, which is correct: it comes from YAML.

**Ctrl+Click in the editor (`ui/editor.py`), API pointers:**

- Override the editor's mouse press (or release) handler.
- Check `event.modifiers()` for the Control modifier.
- `QPlainTextEdit.cursorForPosition(pos)` gives a text cursor at the click (verified to exist in PyQt5;
  PySide6 has the same method in Qt's API).
- `cursor.block().text()` and `cursor.positionInBlock()` tell you the line and column. Find which
  `WIKILINK` match on that line contains the column.
- Call the parent class's handler for normal clicks, so selection still works.

**Incremental updates.** Keep `LinkIndex.update_note(note_id, text)` and `remove_note(note_id)` as the
only ways to change edges, so the invariant has a single place to break. Test them with tiny
hand-written vaults (three or four notes as strings in a dict, no files needed).

**Threads.** If the index is built in a background thread (a `QThread`, or a plain
`threading.Thread` started from `ui/`), hand the finished index to the UI thread in one step. Don't
let the UI read a half-built dict. `core/links.py` itself stays thread-unaware and Qt-free.

## Performance budget

| Work | Budget | Evidence |
|------|--------|----------|
| Parse one note (links + tags) | ~1–2 ms for a typical note; never per keystroke (debounced 300 ms) | Measured ~1.3 ms per 22 KB note |
| Update the index after saving one note | < 5 ms | One note's parse plus a few set operations. Not yet measured. |
| Build `out_links`/`back_links` for 5,000 notes / 20,000 links | < 50 ms | Measured 8 ms |
| Full parse of a 5,000-note vault at startup | Off the UI thread; later skipped for unchanged notes via the cache | Measured 1.2 s parse (plus ~4 s cold file reads) |
| Backlinks panel refresh on switching notes | < 16 ms for 200 backlinks | Reads `links_from` for each source, with no file I/O. Not yet measured. |

## Acceptance criteria

**M3**

- [ ] The sample above gives exactly the expected links and tags (pytest).
- [ ] Links inside ```` ``` ```` and `~~~` fences, including a shorter inner fence, are ignored.
- [ ] Links inside single- and double-backtick inline code are ignored.
- [ ] `[[foo⏎bar]]` is not a link.
- [ ] `#1984` is not a tag, `#y1984` is, `[[#Local heading]]` produces no tag, and `page#frag` produces
      no tag.
- [ ] Each link carries the correct 0-based line number.
- [ ] No Qt import in `core/markdown.py`.

**M8**

- [ ] Resolution: `[[note]]` finds `Note.md` in a subfolder when unique. Two `Note.md` files in
      different folders make `[[Note]]` ambiguous. `[[A/Note]]` picks the right one. `[[Note.md]]` equals
      `[[Note]]`. `[[missing]]` is unresolved.
- [ ] After any sequence of `update_note`/`remove_note` calls in a test, `out_links` and `back_links`
      mirror each other exactly.
- [ ] Creating a note named after an unresolved link resolves that link without rescanning other notes.
- [ ] Ctrl+Click on a resolved link opens the note; on `[[Note#Heading]]` the cursor lands on that
      heading; on a missing link the note is created and opened; on an ambiguous link a chooser
      appears.
- [ ] Ctrl+K wraps a selection in `[[…]]`, or inserts `[[]]` with the cursor inside. One Ctrl+Z undoes
      it.
- [ ] Ctrl+Shift+B toggles the backlinks panel. It lists every linking note with its line, and
      clicking a row opens the source at that line.
- [ ] Saving a note that adds a link to B makes it appear in B's backlinks without restarting.
- [ ] The vault-wide unresolved list shows missing and ambiguous targets with counts.
- [ ] Typing in a 20,000-line note doesn't trigger a link parse per keystroke (verify with a counter in
      a test).
- [ ] (Stretch) Renaming shows a preview of every link change. Cancel changes nothing. Confirm updates
      the links, keeps aliases and headings, and never edits text inside code blocks.

## Out of scope

- Rendering embeds inline (possible later feature, ADR 0002).
- Block references (`^id`) beyond opening the note.
- "Unlinked mentions" (plain-text occurrences of a note's name).
- Counting standard Markdown links `[text](Other%20note.md)` as note links. See open question 1.
- Links inside frontmatter properties.

## Open questions

1. Should `[text](Note.md)` Markdown links to vault files count as links for backlinks and the graph?
   Obsidian supports them ([Obsidian: Links](https://obsidian.md/help/links)), and they need URL
   decoding (`%20`).
2. How should the parser treat `%%comments%%`, 4-space indented code and HTML comments? Obsidian's
   behaviour is not yet verified.
3. Should aliases resolve bare links (rule 6), given that Obsidian's behaviour is unverified?
4. Should tags be case-folded for display (`#Idea` vs `#idea`), or only for grouping?
5. When two notes are ambiguous, should Ctrl+Click remember the user's choice by rewriting the link to
   the path form, or only open it?
