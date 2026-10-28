# Vault search

## Summary

Ctrl+Shift+F opens a search panel that finds words across **every** note in the vault, ranked by
relevance, with a short **snippet** (a few words around each match) for each result. It runs on
**SQLite FTS5**, the full-text search engine built into SQLite, which ships with Python.

The search index is a **disposable cache** at `<vault>/.sojunote/index.db`. The notes are the source of
truth ([ADR 0001](../decisions/0001-markdown-vault.md)). Deleting the index loses nothing: sojunote
rebuilds it. The same index later backs the AI's `search_notes` tool (M12, ADR 0005).

Related: [vault-and-files.md](vault-and-files.md) (note IDs, fingerprints, watcher),
[links-and-backlinks.md](links-and-backlinks.md) (tags and links), [glossary](../glossary.md).

## Milestone(s)

| Milestone | What this spec asks for in it |
|-----------|-------------------------------|
| **M9** Vault search | `core/search.py` (index, incremental re-index, query builder) with tests; `ui/search_panel.py`; the rebuild command |
| M12 AI second brain | The MCP server reuses `core/search.py` (specified in the AI spec) |

## User stories

- I press Ctrl+Shift+F, type `deploy docker`, and see the notes that mention both words, best first,
  each with the sentence where they appear.
- I search `"exact phrase"` and only notes with those words side by side appear.
- I type `pyth*` and find notes with "python" and "pythonic".
- Searching for `cafe` finds "café", and `connect` finds "connected".
- I delete `.sojunote/` by accident. Next start, search still works after a short re-index.

## Behaviour

### 1. The index file

- **Location:** `<vault>/.sojunote/index.db`. The `.sojunote` folder is hidden from the file panel
  ([vault spec §2](vault-and-files.md)).
- **Created** on first open of a vault and filled in the background.
- **Schema version.** The database stores a version number in `PRAGMA user_version` (verified: it
  reads 0 on a new file and keeps a value you set). If the number doesn't match what the code expects,
  sojunote deletes the file and rebuilds it. No migrations are needed for a cache.
- **Damaged or unreadable file.** Verified: opening a non-database file raises
  `sqlite3.DatabaseError: file is not a database`. sojunote then deletes the file, rebuilds it, and
  says so in the status bar. It never crashes, and never shows an empty result list without
  explanation.
- **Journal mode: WAL** (write-ahead logging). The SQLite docs say that in WAL mode "readers do not
  block writers and a writer does not block readers" ([sqlite.org/wal](https://www.sqlite.org/wal.html)).
  That lets the background indexer write while the panel searches. Verified: `PRAGMA
  journal_mode=WAL` returns `wal` on this build. WAL creates two extra files next to the database,
  `index.db-wal` and `index.db-shm`. They are part of the cache too.
- **Caveat:** the same page says WAL "does not work over a network filesystem". A vault on a network
  drive would need the default journal mode. Whether a OneDrive-synced folder causes trouble for a
  live SQLite file (sync locking or uploading the cache) is **not yet verified**. See open question 1.

### 2. What is indexed

One row per note (`*.md`, same rules as the vault listing). Searchable **columns**:

| Column | Content | Ranking weight (proposal) |
|--------|---------|---------------------------|
| `path` | Note ID, e.g. `Projects/Plan.md` | Not searchable (`UNINDEXED`) |
| `title` | Note name (file name without `.md`) | 10 |
| `aliases` | Frontmatter aliases, joined by spaces | 5 |
| `tags` | Frontmatter + inline tags, joined by spaces | 3 |
| `body` | Note text **without** the frontmatter block | 1 |

Canvas files are not indexed in M9. See open question 3.

### 3. Keeping the index fresh (incremental re-index)

A separate plain table records each indexed note's **fingerprint**: path, modification time in
nanoseconds, and size. That's the same `(st_mtime_ns, st_size)` pair the vault uses
([vault spec §6](vault-and-files.md)).

| When | What happens |
|------|--------------|
| **Vault opens** | In a background thread: list the vault with fingerprints and compare with the table. **New** note → read and add. **Changed** fingerprint → read and replace its row. **Gone** → delete its row. Unchanged notes are not read at all. |
| **sojunote saves a note** | Replace that one note's row (after the save succeeded). |
| **Watcher reports a change** | Same as a save, for each changed or removed note. |
| **Rename / delete in sojunote** | Update or delete the row. |

Optional refinement: also store a content hash (`hashlib.blake2b` or `sha1` of the bytes). A file whose
time changed but whose content didn't (some sync tools touch files) is then skipped. Measure before
adding it.

Updating one note means "delete its row, insert the new row" inside one **transaction** (a group of
changes that succeed or fail together). Verified: `UPDATE` and `DELETE` by path both work on a normal
FTS5 table.

### 4. What users can type (query syntax)

sojunote supports a small, forgiving syntax and **translates** it into FTS5's query language:

| You type | Meaning | Example |
|----------|---------|---------|
| words | Notes containing **all** the words, in any order | `deploy docker` |
| `"words in quotes"` | Exact phrase | `"second brain"` |
| `word*` | Words **starting with** this | `pyth*` → python, pythonic |
| `-word` | Exclude notes with this word | `python -django` |

Behaviour that comes from the tokenizer (`porter unicode61`), all verified on this machine:

- **Case doesn't matter.** `Python` finds `python`.
- **Accents don't matter.** `cafe` finds `café`. `unicode61` removes diacritics by default.
- **Word endings don't matter** (English **stemming**). `connect` finds `connected` and `connecting`.
  `cafe` finds `cafes`.
- **Punctuation splits words.** A quoted `"C++"` matches the word `C`, because `+` is not part of a
  token. Searching for symbols isn't supported in M9.

**Why translate instead of passing the text straight to FTS5?** Because many ordinary inputs are
**syntax errors** in FTS5's query language. Verified: each of these raised
`sqlite3.OperationalError`:

| Raw input | Error |
|-----------|-------|
| `C++` | `fts5: syntax error near "+"` |
| `don't` | `fts5: syntax error near "'"` |
| `foo-bar` | `no such column: bar` |
| `a:b` | `no such column: a` |
| `unbalanced "quote` | `unterminated string` |
| `AND` | `fts5: syntax error near "AND"` |
| `(x` | `fts5: syntax error near ""` |

FTS5 only accepts a **bareword** (unquoted word) made of letters, digits, `_` and non-ASCII
characters. Anything else must be a **string** in double quotes, and a `"` inside a string is written
twice (`""`) ([sqlite.org/fts5](https://www.sqlite.org/fts5.html)). Verified: `"C++"`, `"don't"`,
`"foo-bar"` and `"say ""hi"""` all ran without error.

**The translation, as an exercise for `core/search.py`:** write `build_fts_query(user_text) -> str |
None`.

1. Split the input into terms. Text inside `"…"` is one phrase term; a missing closing quote means
   "until the end".
2. Note a leading `-` (exclude) and a trailing `*` (prefix) on each term, then remove them.
3. Wrap every term in double quotes, doubling any `"` inside it.
4. Put `*` **after** the closing quote for prefix terms. Verified: `"pyth"*` matches "python".
5. Join included terms with spaces (FTS5 treats a space as AND). Add each excluded term with `NOT`.
   Verified: `"python" NOT "generators"` works. A query of **only** excluded terms has nothing to
   subtract from, so return `None` and show "Add a word to search for".
6. Empty input → `None` (no search).

Test it with every row of the error table above. Each one must produce a query that runs. Even with
the translation, wrap the search call in `try/except sqlite3.OperationalError` and show "Couldn't
run that search". Never crash.

### 5. Ranking and snippets

- **Ranking:** `bm25()`, the standard relevance score. **Smaller numbers are better matches** ("The
  better the match, the numerically smaller the value returned", [FTS5 docs](https://www.sqlite.org/fts5.html)),
  so sort ascending.
- Per-column weights are passed as extra arguments to `bm25()`, leftmost column first. Verified:
  `bm25(f, 0.0, 10.0, 1.0)` ran and ranked a title match above body matches. Use the weights in
  section 2 as a starting point and tune them by feel.
- **Snippets:** `snippet(table, column, before, after, ellipsis, max_tokens)`.
  - A negative column picks the best column automatically. Verified: with column `-1` a title match
    returned the title.
  - `max_tokens` must be between 1 and 64 (FTS5 docs).
  - Example output: `I was [connecting] to the café…`.
  - Use marker strings that can't appear in notes (for example the control characters `\x02` and
    `\x03`), then turn them into bold in the panel. Using `[` and `]` would clash with real brackets
    in notes.
- Show at most **50** results, with a "Show more" row.

### 6. Search panel (Ctrl+Shift+F)

A side panel, collapsible like the others.

- A query box at the top. Results update **~300 ms after you stop typing** (debounced) and
  immediately on Enter.
- Header: "N notes".
- Each result shows:
  - the note title
  - its folder, dimmed
  - one snippet with matched words in bold
- Up/Down move through results. Enter or a click opens the note and puts the cursor on the first line
  containing any of the search words (case-insensitive plain-text search in the note; stemming means
  it may not find the exact form, and then the note opens at the top).
- If the index is still building, show "Indexing… (1,234 / 5,000)". Results from the part already
  indexed may be shown.
- An empty query shows a one-line help text: `words  "phrase"  prefix*  -exclude`.

This is different from **Ctrl+F** (find in the current note, editor spec) and **Ctrl+H** (find &
replace in the current note).

### 7. Rebuild command

Command palette (Ctrl+P) → **Rebuild search index**: close connections, delete `index.db` (and its
`-wal`/`-shm` files), then re-index everything in the background with progress in the status bar.
Searching keeps working on partial results meanwhile. This is the "turn it off and on again" for the
cache, and it must always be safe.

### 8. Safety: parameterised queries

**SQL injection** is when text from outside (a note, a search box, a file name) is pasted into an SQL
command and changes what the command does. Python's `sqlite3` docs warn: "beware of using Python's
string operations to assemble queries, as they are vulnerable to SQL injection attacks"
([sqlite3 docs](https://docs.python.org/3/library/sqlite3.html#how-to-use-placeholders-to-bind-values-in-sql-queries)).

Verified on this machine with a two-row table and the "file name" `x' OR '1'='1`:

| Code | Rows returned |
|------|---------------|
| `f"SELECT path FROM notes WHERE path = '{name}'"` (string formatting) | **both rows**: the quote closed the string and `OR '1'='1'` matched everything |
| `"SELECT path FROM notes WHERE path = ?", (name,)` (placeholder) | none, correctly |

Rules for `core/search.py`:

1. **Every** value goes in through a `?` placeholder: paths, note text, the FTS query string. No
   f-strings, `%` or `.format()` building SQL with data.
2. Table and column names can't be placeholders, so they are **fixed strings in the code**, never
   taken from input.
3. A placeholder protects the **SQL**, but the MATCH value is still parsed as FTS5's own query
   language. That's why section 4's translation exists as well. They solve two different problems.

### 9. Threads

- Verified: a `sqlite3` connection used from a thread other than the one that created it raises
  `ProgrammingError` ("SQLite objects created in a thread can only be used in that same thread"). That
  is the default `check_same_thread=True` behaviour
  ([sqlite3 docs](https://docs.python.org/3/library/sqlite3.html)).
- So: the background indexer opens **its own** connection, and the UI thread opens another one for
  queries. With WAL (section 1), they don't block each other.
- `with connection:` commits or rolls back a transaction but does **not** close the connection (the
  docs say so explicitly). Close connections yourself when the vault closes.

## Keybindings

From [keybindings.md](../keybindings.md):

| Key | Action |
|-----|--------|
| Ctrl+Shift+F | Open or focus the search panel (select the query text) |
| Ctrl+F | Find in the current note (editor spec, not this panel) |
| Ctrl+H | Find & replace in the current note (editor spec) |

Inside the panel: Enter, Up/Down, Esc (focus back to the editor). These are widget-local keys.
"Rebuild search index" has no key; it's in the command palette.

## Data & formats

`<vault>/.sojunote/index.db`, an SQLite 3 database. Described here, **not** written out as SQL. Writing
the `CREATE` statements is part of the M9 exercise.

| Table | Kind | Columns | Purpose |
|-------|------|---------|---------|
| `files` | normal table | `path` (primary key), `mtime_ns`, `size`, optional `hash` | Which notes are indexed, and their fingerprints |
| `notes_fts` | FTS5 virtual table, `tokenize='porter unicode61'` | `path UNINDEXED`, `title`, `aliases`, `tags`, `body` | The searchable text |
| (M8, optional) `links` | normal table | `source`, `target_raw`, `line`, … | Lets the link index skip re-parsing (links spec) |
| `PRAGMA user_version` | built-in | an integer | Schema version, so a mismatch triggers a rebuild |

**Why a normal FTS5 table, not "external content"?** FTS5 can index text stored in another table
(**external content**, `content='notes'`). That avoids storing the text twice, but the FTS docs say
keeping the two in sync "is still the responsibility of the user". In practice that means triggers,
and the special `'rebuild'` command after a mismatch. Research verified that this works on this build.
A normal FTS5 table stores its own copy of the text, which costs disk space, but one `DELETE` plus one
`INSERT` per note is the whole sync story. For a disposable cache, simple wins. Revisit only if the
file size becomes a problem.

**Substring search (trigram), measured and deferred.** The `trigram` tokenizer finds any 3+ character
fragment (`ecor` finds "decorators"). Fragments shorter than 3 characters match nothing (verified:
`co` → 0 rows; the FTS5 docs agree). Cost on the same 5,000 synthetic notes (~2.3 KB each, random
words):

| Tokenizer | Build | File size | Query (with snippet, top 50) | Re-index one note |
|-----------|-------|-----------|------------------------------|-------------------|
| `porter unicode61` | 0.45 s | 29.9 MB | 2.9 ms | 30 ms |
| `trigram` | 3.4 s | 86.9 MB | 2.5 ms | 43 ms |

Decision (proposed): ship M9 with `porter unicode61` only. Add a trigram table later if word search
proves not enough. Random-word test data indexes worse than real prose, so real sizes are probably
smaller (not yet verified on a real vault).

## Implementation notes

- **Module:** `sojunote/core/search.py`. Pure Python plus the standard-library `sqlite3`, no Qt. A
  possible shape: `SearchIndex(vault_root)` with `sync(vault)`, `update_note(note_id, text, fp)`,
  `remove_note(note_id)`, `search(user_text, limit=50) -> list[Hit]`, `rebuild()`. `Hit` is a small
  dataclass: path, title, snippet, score.
- **Verified environment:** Python 3.13.14's `sqlite3` reports SQLite **3.50.4**, and
  `CREATE VIRTUAL TABLE … USING fts5(…)` works. On other machines, check with
  `sqlite3.sqlite_version` and a test that creates an FTS5 table. CI on GitHub's Ubuntu image is
  **not yet verified** to have FTS5. Add that test early so CI tells you.
- **Bulk insert:** use `executemany` inside one transaction for the first build. Committing per note
  is much slower: one note's replace-plus-commit took ~30 ms, while all 5,000 in one transaction took
  0.45 s.
- **Reading files for indexing** goes through `Vault.read` (UTF-8 rules, BOM handling), never a second
  file-reading path.
- **Frontmatter** is stripped from `body` using the same function the vault uses to find it.
- **Tests (pytest, `tmp_path`):**
  - build an index from three tiny notes
  - change one and check only it is re-read (count reads with a fake vault)
  - delete one
  - search each user-syntax form
  - run every bad input from the error table
  - check the placeholder rule by searching for a path containing `'`
- **Background work** in `ui/`: a `QThread` worker or a plain `threading.Thread` that calls
  `SearchIndex.sync`, reporting progress via a Qt signal. The core stays unaware of threads, apart
  from opening its own connection.

## Performance budget

| Operation | Budget | Evidence |
|-----------|--------|----------|
| Search query incl. snippets, 5,000 notes | < 50 ms (fine on the UI thread) | Measured 2.9 ms (synthetic data) |
| Re-index one saved note | < 100 ms, off the UI thread | Measured 30 ms including commit |
| First full build, 5,000 notes | Background only; UI stays responsive | Measured 0.45 s to index, but reading the files took ~4 s in the vault benchmark |
| Startup sync with nothing changed | < 1 s for 5,000 notes, background | Walk + stat measured 355 ms; no file reads needed |
| Typing in the search box | Debounced ~300 ms; no query per keystroke | Design rule |

## Acceptance criteria

- [ ] Opening a vault creates `.sojunote/index.db`, and search works once indexing finishes. The UI
      stays responsive during indexing.
- [ ] Deleting `.sojunote/` while sojunote is closed → next start rebuilds it with no error.
- [ ] Replacing `index.db` with garbage bytes → sojunote rebuilds it and reports this in the status bar.
- [ ] Changing `PRAGMA user_version` to a wrong number → rebuild on next start.
- [ ] Saving a note makes new words searchable within 1 s. Words removed from it stop matching.
- [ ] Editing a note in another program makes the change searchable (via the watcher).
- [ ] On restart, unchanged notes are **not** re-read (test with a counting fake vault).
- [ ] `deploy docker` returns only notes with both words. `"second brain"` matches only the phrase.
      `pyth*` matches "python". `python -django` excludes notes with "django".
- [ ] `cafe` finds "café". `connect` finds "connecting".
- [ ] Every input in the error table (`C++`, `don't`, `foo-bar`, `a:b`, `unbalanced "quote`, `AND`,
      `(x`) returns results or an empty list. None raises an exception or shows a traceback.
- [ ] A title match ranks above a note that only mentions the word once in the body.
- [ ] Each result shows a snippet with the matched words in bold. Clicking opens the note at a line
      containing a search word.
- [ ] Searching for text containing `'` (e.g. `don't`) or a path with `'` works, proving placeholders
      are used. A code review finds no SQL built with f-strings, `%` or `.format()`.
- [ ] "Rebuild search index" deletes and rebuilds the index while the app stays usable.
- [ ] `core/search.py` imports no Qt module.

## Out of scope

- Semantic or "meaning" search with embeddings (ADR 0005: only if keyword search proves
  insufficient).
- Search-and-replace across the vault.
- Regular-expression search.
- Searching inside canvases and attachments (PDF, images).
- Filters like `tag:` or `path:` in the query box (possible stretch, since `tags` is already a column).
- Fuzzy or typo-tolerant search.

## Open questions

1. **OneDrive and `.sojunote/`.** Will OneDrive try to sync `index.db` while SQLite has it open
   (wasting upload bandwidth or causing locks)? If so, should the cache move to the per-user cache
   folder, keyed by vault path, instead of inside the vault? Not yet verified. Test in M9.
2. Should the tag column use the `unicode61` tokenizer **without** porter stemming, so `#plans` and
   `#plan` stay different? (One FTS table has one tokenizer, so this would need a second table or a
   plain `tags` table.)
3. Index canvas text cards (JSON Canvas `text` nodes) in M11?
4. Is ~300 ms the right debounce for search, or should it search only on Enter for very large vaults?
5. Do the weights in section 2 feel right on the real vault? Tune them after M9 with real notes.
