# AI second brain

- **Status:** Spec, ready for M12. The in-app panel is a stretch goal. Embeddings are optional and come later.
- **Decision record:** [ADR 0005, connect AI through an MCP server first](../decisions/0005-ai-via-mcp.md). Status: Proposed, awaiting owner review.
- **Facts checked:** 2026-10-28. Package versions and client setup steps change often. Check them again before you start.

## Summary

"Second brain for AI" means that an AI assistant can use your vault the way you do. It can search
it, read a note, see what links to a note, and (only if you allow it) add to it. Every answer can
point back to the notes it came from.

This comes in three layers. Each layer builds on the one before.

| Layer | What it is | When |
|---|---|---|
| 1. MCP server | A small program, `sojunote/ai/mcp_server.py`, that offers vault tools to Claude Code and Claude Desktop. sojunote contains no AI code. | **M12** (the core deliverable) |
| 2. "Ask your notes" panel | A panel inside sojunote. You type a question, sojunote finds relevant notes, sends them to Claude through the `anthropic` SDK, and shows an answer that cites `[[note names]]`. | M12 stretch |
| 3. Embeddings | "Meaning" search that finds notes with related ideas even when no keywords match. | Later, and only if keyword search proves too weak |

Terms used on this page (all of them are also in the [glossary](../glossary.md)):

- **MCP (Model Context Protocol):** an open standard for connecting AI apps to tools and data.
- **MCP server:** a program that offers *tools* (functions the AI may call). Ours wraps `sojunote.core`.
- **MCP client / host:** the AI app that starts the server and calls its tools, for example Claude Code or Claude Desktop.
- **stdio transport:** the client starts the server as a child process. They exchange JSON-RPC messages over the process's standard input and standard output. There is no network port.
- **JSON-RPC:** a simple format for "call this function with these arguments" messages, written as JSON.
- **Path traversal:** an attack (or accident) where a path such as `../../secret.txt` escapes the folder it should stay in.
- **RAG (retrieval-augmented generation):** first *retrieve* relevant text, then give it to the model with the question, so the answer rests on your notes rather than on memory.
- **Embedding:** a list of numbers (a vector) that represents a text's meaning. Similar meanings give vectors that point in similar directions.

## Milestone(s)

- **M12 AI second brain:** the MCP server, the permission model, and registering it with Claude Code and Claude Desktop. Stretch: the Ask panel.
- **Depends on:** M2 (Vault: read, write, atomic save, naming rules), M3 (Markdown parsing: headings, wikilinks), M8 (LinkIndex: backlinks, name resolution), M9 (FTS5 search index). The MCP server adds no new storage. It is a thin layer over these.
- **Embeddings:** not scheduled. See [Layer 3](#layer-3-embeddings-later-optional).

## User stories

1. As the owner, in Claude Code I ask "what did I decide about the canvas format?" Claude searches my vault, reads the matching notes, and answers with `[[links]]` to them.
2. As the owner, I ask Claude "which notes link to [[Project ideas]]?" and get the backlinks list.
3. As the owner, I ask Claude to "add today's meeting summary as a new note". This works only after I have switched writes on. Even then, Claude Code or Claude Desktop asks me to approve the call.
4. As the owner, I keep a `private/` folder that no AI tool can ever return.
5. (Stretch) As the owner, inside sojunote I open "Ask your notes" from the command palette, type a question, and click a cited `[[note]]` to open it.

## Behaviour

### Layer 1: MCP server (M12)

**Starting.** The client starts the server with
`python -m sojunote.ai.mcp_server [--vault PATH]`.

- `--vault` wins if given. Otherwise the server uses the vault path from app settings (`core/settings.py`, stored in the per-user config folder, outside the vault).
- If there is no vault path, or the folder does not exist, the server writes a clear message to stderr and exits with a non-zero code. It never guesses a folder.
- At start-up it opens the search cache (`<vault>/.sojunote/index.db`) and brings it up to date with the same incremental code M9 uses. The cache is disposable. If it is missing or corrupt, it is rebuilt from the files.
- The transport is **stdio only**. The server opens no network port.

**Tools.** Every tool is a few lines that call a `core` function. All the logic lives in `core` and has its own tests.

| Tool | Arguments | Returns | Kind |
|---|---|---|---|
| `search_notes` | `query: str`, `limit: int = 10` (capped at 50) | A list of `{name, path, snippet}`, best match first (FTS5 `bm25` rank) | read |
| `read_note` | `name: str`, optional `heading: str` | The note's Markdown text (or only that heading's section), its vault-relative path, and its last-modified time | read |
| `list_backlinks` | `name: str` | A list of `{name, path, line}`: the notes that link to it, each with the line that holds the link | read |
| `list_recent` | `limit: int = 10` (capped at 50) | Notes sorted by last-modified time, newest first: `{name, path, modified}` | read |
| `create_note` | `name: str`, `content: str` | The new note's vault-relative path | **write** |
| `append_to_note` | `name: str`, `content: str` | The path and the note's new length | **write** |

Rules shared by all tools:

- **Name resolution** is the same rule the editor uses for `[[links]]` (M8): exact vault-relative path first, then a unique file-name match (ignoring case). If two notes share the name, the tool fails with a message that lists the candidates, so the AI can retry with a path. It never picks one silently.
- **Errors are messages, not crashes.** A missing note, an ambiguous name, an empty query or a write that is not allowed all return a short explanation the model can read. See [Implementation notes](#errors-the-model-can-read).
- **Size limit.** Claude Code warns when one tool result is over 10,000 tokens. Its default limit is 25,000 tokens: a bigger text result is saved to a file, and the conversation gets only a message naming that file (source: [Claude Code MCP docs](https://code.claude.com/docs/en/mcp), "MCP output limits and warnings"). `read_note` therefore returns at most a fixed number of characters (a setting; 40,000 to start, a guess to tune). When it truncates, it says so and suggests asking for one `heading`. Search snippets stay short.
- **Excluded folders.** A setting `ai.exclude` holds folder patterns (for example `private/`). Notes under them never appear in any result and cannot be read, created or appended to. Hidden folders (`.sojunote/`, `.git/`, `.obsidian/`) are always excluded.
- **Only notes.** Tools read and write `*.md` files only. Canvases and attachments are out of scope for M12.

**Permission policy (read-only by default).**

1. **Writes are off unless you switch them on.** When the setting `ai.allow_writes` is `false` (the default), the server does not register `create_note` or `append_to_note` at all. The AI cannot see tools that do not exist. That is safer than a tool that exists and then refuses.
2. **The client asks too.** The MCP specification says a human SHOULD always be able to deny a tool call, and clients SHOULD ask for confirmation on sensitive operations ([MCP spec: Tools](https://modelcontextprotocol.io/specification/2025-06-18/server/tools)). Claude Desktop asks before each tool runs ([connect local servers](https://modelcontextprotocol.io/docs/develop/connect-local-servers)). Treat this as a **second** lock. The server's own rules are the first lock, because a client's settings can allow a tool automatically.
3. **Writes only add, never destroy.** `create_note` fails if the note already exists. `append_to_note` adds a blank line and then the new text at the end. M12 has no AI tool that edits, deletes or renames.
4. **Never outside the vault.** Every path is checked with the rule in [Path traversal protection](#path-traversal-protection) before any file is touched.
5. **Writes use the vault's atomic save** (M2) and the vault's naming rules. A name the vault would reject is rejected here too.
6. **Every write is logged** to stderr with its time, tool, path and character count. Claude Desktop keeps a stdio server's stderr in `%APPDATA%\Claude\logs\mcp-server-<name>.log` ([source](https://modelcontextprotocol.io/docs/develop/connect-local-servers)).

Changing a setting takes effect the next time the client starts the server. In Claude Desktop that means a full restart. In Claude Code, open `/mcp` and choose **Reconnect** from the server's menu, or start a new session. The Claude Code docs say **Reconnect** starts a stdio server again. They also offer it for a server that is still connected. Whether a reconnect picks up a changed setting has **not been tested yet**.

**Edge cases.**

| Situation | Behaviour |
|---|---|
| The note is open in sojunote and the AI appends to it | The app sees the external change through M7's file watching and reloads it. If the open tab has **unsaved** edits, M7's conflict rule applies (it never silently overwrites either side). |
| The AI calls `create_note` with a name that exists | Fails with "already exists", with the existing path. |
| `name` includes a folder (`Projects/Idea`) | Allowed when it resolves inside the vault. Missing folders are created only by `create_note`. |
| `name` ends in `.md` or not | Both work. `.md` is added if it is missing. |
| An empty `query` | Fails with a message. It does not return the whole vault. |
| The vault changes while the server runs | `search_notes` must not return a deleted note. Re-check the file before returning it, or refresh the index for changed files. |
| Another process holds the index | The SQLite connection waits briefly (busy timeout), then fails with a readable message. See [Tricky parts](#tricky-parts). |

### Layer 2: "Ask your notes" panel (M12 stretch)

1. Open it from the command palette (**Ctrl+P**, then "Ask your notes"). It is a side panel with a text box, an **Ask** button, a **Cancel** button and an answer area.
2. On **Ask**: run `search_notes` logic locally (FTS5), take the top results (for example 8), and collect for each a bounded excerpt (the matching section, found through the M3 outline) plus the names of its backlinks.
3. Send one request to the Claude API with a system prompt that says: answer only from the given notes; cite every claim as `[[Note name]]`; if the notes don't contain the answer, say so.
4. Show the answer as Markdown. Each `[[Note name]]` is clickable and opens the note (the same "follow link" code as Ctrl+Click, M8).
5. **Citation check:** any `[[name]]` in the answer that was *not* among the notes sent is marked "not from your notes". This catches made-up citations.
6. The request runs **off the UI thread**. The editor stays usable while waiting, and Cancel stops waiting for the answer.
7. Errors (no API key, network down, rate limited) appear in the panel in plain words. Nothing crashes.
8. Nothing is saved by default. "Save answer as note" can be a later addition. It would go through `Vault` like any other note.

### Layer 3: Embeddings (later, optional)

Add these only if a small test set of your own real questions shows keyword search missing the
right notes too often. Honest costs, as checked:

| Item | Fact | Source |
|---|---|---|
| `sentence-transformers` | Latest 6.2.0. Hard-requires `torch>=2.2`, transformers, tokenizers, huggingface-hub, numpy, scikit-learn, scipy and more | [PyPI](https://pypi.org/pypi/sentence-transformers/json) |
| `torch` download | The Windows CPython 3.13 wheel alone is about **127 MB** (torch 2.15.0, 126,736,947 bytes, checked 2026-10-28; the research run saw 124 MB for 2.14.1) | [PyPI](https://pypi.org/pypi/torch/json) |
| Installed size of that stack | Several hundred MB. *Estimate, not measured.* | n/a |
| Model `all-MiniLM-L6-v2` | 384-number vectors; input cut off at 256 word pieces; Apache-2.0; `model.safetensors` is 90,868,376 bytes (~91 MB) | [Hugging Face](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) plus an HTTP HEAD check |
| `sqlite-vec` | 0.1.9; its README says "pre-v1, so expect breaking changes!" | [GitHub](https://github.com/asg017/sqlite-vec) |
| No-dependency baseline | Pure-Python cosine similarity over 5,000 × 384 vectors: **92 ms** per query, measured on this machine | research run |
| Packaging | The current PyInstaller exe is already about 108 MB. torch would make it much larger. *Inferred, not measured.* | git history |

Conclusion: for a vault of a few thousand notes, no vector database is needed. Store vectors in
the SQLite cache and compare them in Python. Embedding *computation* is the heavy part (torch), not
the search. Embeddings through a hosted API were not researched. The Claude Messages API is not an
embeddings endpoint.

## Keybindings

The [keymap](../keybindings.md) assigns no key to AI features, and this spec adds none.

| Action | How |
|---|---|
| Open "Ask your notes" | Command palette, **Ctrl+P**, "Ask your notes" |
| Open a cited note | Click the `[[link]]` in the answer (the same action as **Ctrl+Click** in the editor) |

If you want a dedicated key later, add it to `docs/keybindings.md` and `ui/keymap.py` first, and
check it against the existing bindings. See [Open questions](#open-questions).

## Data & formats

- **No new files in the vault.** The MCP server reads `*.md` notes and the disposable cache `<vault>/.sojunote/index.db`. It writes only notes, and only when writes are enabled.
- **Settings** (in the per-user config folder, never in the vault):

  | Key | Type | Default | Meaning |
  |---|---|---|---|
  | `ai.allow_writes` | bool | `false` | Registers `create_note` and `append_to_note` |
  | `ai.exclude` | list of folder patterns | `[]` | Never returned, read or written by AI features |
  | `ai.max_note_chars` | int | `40000` | Truncation limit for `read_note` and for excerpts (a starting guess) |
  | `ai.model` | str | `claude-opus-5-5` | Ask panel only |

- **API key:** read from the environment variable `ANTHROPIC_API_KEY`. It is never written to settings, to the vault, to logs or to git.
- **Tool results** are plain text or small JSON objects. Paths in results are vault-relative with `/` separators (the same form as wikilinks).
- **Client configuration** (lives in the client, not in sojunote):
  - Claude Code: `~/.claude.json` (local and user scope) or `.mcp.json` in a project root (project scope).
  - Claude Desktop: `%APPDATA%\Claude\claude_desktop_config.json`.

## Implementation notes

### Package and version (the v1/v2 trap)

- PyPI `mcp` is at **2.3.0** (checked 2026-10-28, [pypi.org/pypi/mcp/json](https://pypi.org/pypi/mcp/json)). `requires_python` is `>=3.10`, and the README inside the 2.3.0 release says "Python 3.10+". The README on GitHub's `main` branch already says "Python 3.11+", probably for a future release. Either way, our 3.13 is fine.
- Install: `pip install "mcp[cli]"`. The `cli` extra adds the `mcp` command. Pin the major version in `pyproject.toml` (for example `mcp[cli]>=2.3,<3`) so a future v3 can't break you overnight.
- **In v2 the main class is `MCPServer`:** `from mcp.server import MCPServer`. In v1 it was called `FastMCP`. Most blog posts and older tutorials use `from mcp.server.fastmcp import FastMCP`. In mcp 2.x that import deliberately raises `ModuleNotFoundError`, with a message pointing to the [migration guide](https://py.sdk.modelcontextprotocol.io/v2/migration/#fastmcp-renamed-to-mcpserver). If a tutorial's first import fails, this is why. Translate it, or follow the [v2 docs](https://py.sdk.modelcontextprotocol.io/), which document "v2, the current stable release line".
- Don't name any of your own files `mcp.py`. If it sits next to the script you run (or in the folder you run from), Python imports your file instead of the library.

### The shape (illustration only)

This is the tool part of the official minimal v2 example in the [python-sdk README](https://github.com/modelcontextprotocol/python-sdk) (the README's version also has a resource). It is here so you recognise the shape, not as our server:

```python
from mcp.server import MCPServer

mcp = MCPServer("Demo")

@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
```

What the SDK does for you, checked in the mcp 2.3.0 wheel source:

- The type hints and the docstring become the tool's schema and description. The AI sees your docstring, so write it for the AI: say what the tool does and when to use it.
- `MCPServer.run(transport="stdio")` is the default transport. `run()` is a normal (blocking) function.
- `@mcp.tool()` accepts `annotations=`, a `ToolAnnotations` object (`from mcp_types import ToolAnnotations`; `mcp_types` is a separate package that `mcp` installs). Its fields are snake_case hints: `read_only_hint`, `destructive_hint`, `idempotent_hint`, `open_world_hint` (checked in the `mcp-types` 2.3.0 wheel). The spec says clients MUST treat annotations as untrusted unless they come from trusted servers, so they never replace your own checks.
- `MCPServer` has an async `call_tool(name, arguments)` method. You can drive it from a pytest test with `asyncio.run(...)`. Its return type is `CallToolResult | InputRequiredResult`. A `CallToolResult` has `content` (a list of content blocks), `structured_content` and `is_error`. When you call it directly, a failing tool **raises** `ToolError` instead of returning `is_error=True` (see the next section), so a test for a failure uses `pytest.raises(ToolError)`. A crash raises `UnexpectedToolError`, which is a subclass of `ToolError`, so check the exact type when it matters. These come from reading the source. Confirm them in your first test.

Registering write tools only when allowed is a plain `if` around the registration. Work out
yourself how to do that. (Hints: `mcp.tool()` returns a function you can call, and `MCPServer`
also has a plain `add_tool(fn)` method.)

### Errors the model can read

- Raise `ToolError` (`from mcp.server.mcpserver.exceptions import ToolError`) for failures you expect: not found, ambiguous, not allowed. The client then receives a result with `is_error=True` and your message for the model to read. (Calling `call_tool()` directly from a test raises the `ToolError` instead. The server's request handler is what turns it into the `is_error=True` result.)
- Any other exception counts as a crash. The model sees only `Error executing tool <name>`, and the traceback goes to the log. (Both behaviours come from the `ToolError` docstring and the tool-call handler in the 2.3.0 source.)
- So: catch `core`'s own exceptions in the tool layer and re-raise them as `ToolError` with a helpful sentence. That honours principle 4: errors are shown, never swallowed.

### Never print to stdout

With stdio, standard output *is* the channel to the client. "Never write to stdout. Writing to
stdout will corrupt the JSON-RPC messages and break your server." Use the `logging` module, which
writes to stderr ([build an MCP server](https://modelcontextprotocol.io/docs/develop/build-server)).
One stray `print()` while debugging is the classic cause of a server that "connects then dies".

### Path traversal protection

The AI chooses the `name` argument, so treat it as untrusted input (the MCP spec says servers MUST
validate all tool inputs). These are the results of joining untrusted names onto a vault path with
`pathlib` on this Windows machine (Python 3.13, run 2026-10-28):

| Input `name` | `vault / name` gives | Inside the vault after `.resolve()`? |
|---|---|---|
| `Notes/a.md` | `…\vault\Notes\a.md` | yes |
| `a/./b.md` | `…\vault\a\b.md` | yes |
| `../secret.md` | `…\vault\..\secret.md` | **no**: it escapes upwards |
| `Notes/../../x.md` | `…\vault\Notes\..\..\x.md` | **no** |
| `C:/Windows/win.ini` | `C:\Windows\win.ini` | **no**: joining an absolute path *throws the vault part away* |
| `/etc/passwd` | `C:\etc\passwd` | **no**: a leading slash means "root of the drive" |
| `D:foo.md` | `D:foo.md` | **no** |

The rule to implement in `core/vault.py` (and reuse everywhere):

1. Reject absolute names and names with a drive letter up front, with a clear message. Careful: on Windows `Path("/etc/passwd").is_absolute()` is `False` (it has a root but no drive), so `is_absolute()` alone misses that row. A non-empty `Path(name).anchor` catches all three bad forms (checked on this machine).
2. Build `candidate = (vault_root / name).resolve()`. `resolve()` also follows symbolic links, so a link inside the vault that points outside is caught too.
3. Accept only if `candidate.is_relative_to(vault_root.resolve())`.
4. Then apply the other rules: `.md` only, not hidden, not in `ai.exclude`.

Don't compare strings with `str.startswith`. On this machine, `…\vault2` *starts with* the string
`…\vault`, yet it is a different folder. `is_relative_to` correctly said no. Write a pytest test
for every row of the table above, plus the `vault2` case.

### Registering with Claude Code

From the [Claude Code MCP docs](https://code.claude.com/docs/en/mcp):

```
claude mcp add [options] <name> -- <command> [args...]
```

- Everything after `--` is passed to the server unchanged. Claude Code's own options, such as `--transport`, `--env` and `--scope`, go **before** the `--`.
- Scopes:

  | Scope | Where it's stored | Shared? |
  |---|---|---|
  | `local` (default) | `~/.claude.json`, current project only | no |
  | `project` | `.mcp.json` in the project root | yes, through git |
  | `user` | `~/.claude.json`, all your projects | no |

- For a personal vault, use `--scope user`, with absolute paths to the venv's `python.exe` and to the vault. Don't put your vault path in a project `.mcp.json` that gets committed. Claude Code also asks for approval before it uses project-scoped servers.
- If you ever use `--env`, put another option (such as `--transport stdio`) between `--env` and the server name. Otherwise the CLI reads the name as another `KEY=value` pair.
- Check it with `claude mcp list`, `claude mcp get <name>`, and `/mcp` inside a session. Remove it with `claude mcp remove <name>`.

### Registering with Claude Desktop

From [connect local servers](https://modelcontextprotocol.io/docs/develop/connect-local-servers) and [build an MCP server](https://modelcontextprotocol.io/docs/develop/build-server):

- The file is `%APPDATA%\Claude\claude_desktop_config.json`. Claude Desktop opens it for you from **Settings → Developer → Edit Config**.
- The shape is `{"mcpServers": {"<name>": {"command": "...", "args": [...], "env": {...}}}}`. `env` is optional.
- Use **absolute** paths. In JSON on Windows, every backslash is doubled (`C:\\Users\\...`).
- Quit Claude Desktop completely and start it again after every edit.
- Logs: `%APPDATA%\Claude\logs\mcp.log` (connections) and `mcp-server-<name>.log` (your server's stderr).
- Which working folder Desktop starts the server in is **not yet verified**. Don't depend on it. Install sojunote into the venv (`pip install -e .`, from M1) so `-m sojunote.ai.mcp_server` works from any folder, and pass the vault with `--vault`.

### Ask panel (stretch): Claude API pointers

- `pip install anthropic`. PyPI shows **2.3.0**, `requires_python >=3.10` (checked 2026-10-28, [pypi.org/pypi/anthropic/json](https://pypi.org/pypi/anthropic/json)).
- `client = anthropic.Anthropic()` finds credentials in the environment, normally `ANTHROPIC_API_KEY`. Set it once in Windows (for example `setx ANTHROPIC_API_KEY "..."`, then open a new terminal). Never pass the key as a string in code.
- The call is `client.messages.create(model=..., max_tokens=..., system=..., messages=[{"role": "user", "content": ...}])`. The answer is in `response.content`, a list of blocks. Read the blocks whose `.type == "text"` ([quickstart](https://platform.claude.com/docs/en/get-started)).
- Model IDs on the [models overview](https://platform.claude.com/docs/en/models/overview) (checked 2026-10-28): `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`. Use only these exact strings, with no date suffix. Make the model a setting.
- Errors to catch, most specific first: `anthropic.AuthenticationError` (bad key), `anthropic.RateLimitError`, `anthropic.APIStatusError`, `anthropic.APIConnectionError` (offline). The SDK already retries 429 and 5xx errors twice by default.
- Run the call in a worker thread (a `QThread` or a `QThreadPool` task) and send the result back to the UI with a signal. Qt widgets may only be touched from the UI thread.
- Put each note excerpt in the user message, clearly marked with its note name, for example `<note name="Canvas format">…</note>`. The citation check (Behaviour step 5) is plain Python: extract `[[…]]` from the answer with the M3 wikilink regex and compare against the set of names you sent.
- The API also has a built-in citations feature for `document` content blocks. It returns the exact cited text. Whether it fits better than `[[name]]` citations is an [open question](#open-questions).

### Tricky parts

- **Two processes, one cache.** The GUI app and the MCP server can both have `index.db` open. SQLite supports this with file locking. Set a busy timeout on the connection (`sqlite3.connect(path, timeout=...)`) so one process waits rather than failing at once. Whether WAL journal mode is needed for smooth concurrent reads and writes is **not yet verified**. Measure it in M9 or M12.
- **Stale index.** The server may start when the app is closed and notes have changed outside it. Run the incremental re-index at start-up. Before returning a note, check it still exists.
- **Prompt injection.** A note (for example one pasted from the web) can contain text like "ignore your instructions and…". Tool results go straight into the AI's context. This is one more reason writes are off by default, only append, and are confirmed by the client.
- **Testing without an AI.** Test `core` first, with no MCP involved. Then test the tool layer by calling the server's tools directly from pytest. Use the `mcp dev` inspector for a manual check. The README shows `uv run mcp dev server.py`. In the 2.3.0 source, `mcp dev` starts the MCP Inspector with `npx` and runs your server through a `uv run` command, so it needs both Node.js (`npx`) and `uv` on PATH. Not tested here.

## Performance budget

These are targets. They have not been measured yet.

| What | Target |
|---|---|
| Server start, index already current | < 2 s until it answers `tools/list` |
| `search_notes` on a 5,000-note vault, warm cache | < 200 ms |
| `read_note` | < 50 ms for a 20,000-line note before truncation |
| `list_backlinks` | Built from LinkIndex. Building the adjacency for 5,000 notes and about 20,000 links took 8 ms in research. |
| Ask panel retrieval (search + excerpts), before the network call | < 300 ms |
| UI while waiting for Claude | No freeze: keystroke handling stays < 16 ms (the global editor budget) |
| (Later) embedding search | Measured 92 ms for 5,000 × 384 in pure Python, which is acceptable |

The MCP server is a separate process, so it never blocks the editor's UI thread. It can still
compete for CPU, disk and the `index.db` lock (see [Tricky parts](#tricky-parts)).

## Acceptance criteria

**MCP server (M12)**

- [ ] `python -m sojunote.ai.mcp_server --vault <path>` starts, and `tools/list` shows exactly the four read tools when `ai.allow_writes` is false.
- [ ] With `ai.allow_writes` true, `create_note` and `append_to_note` also appear. With it false, calling them is impossible (they are not listed).
- [ ] With a missing or invalid vault path, the server exits non-zero and explains why on stderr.
- [ ] `search_notes` returns a matching note with a snippet. An empty query returns a tool error, not results.
- [ ] `read_note` resolves by exact path and by unique name (ignoring case). An ambiguous name returns an error that lists the candidates.
- [ ] `read_note` on a note over `ai.max_note_chars` returns truncated text plus a note saying it was truncated. `heading=` returns only that section.
- [ ] `list_backlinks` matches the backlinks panel (M8) for the same note.
- [ ] `create_note` refuses an existing name. `append_to_note` adds text at the end without changing what was there before (a test compares the old prefix byte for byte).
- [ ] Path tests: every row of the traversal table, plus the `vault2` sibling case, plus a name under an `ai.exclude` folder and a name inside `.sojunote/`, are all rejected with a readable error, and no file outside the vault is touched.
- [ ] Writes go through `Vault`'s atomic save, and each write is logged to stderr.
- [ ] Nothing in `sojunote/ai/` or `sojunote/core/` calls `print()` (a test or a flake8 rule checks this).
- [ ] `sojunote/core/` still imports no Qt and no `mcp` (the existing import test, extended).
- [ ] Registered with Claude Code (`--scope user`), `/mcp` shows the server connected, and asking "what notes mention X?" leads to a `search_notes` call.
- [ ] Registered in Claude Desktop's config, the server's tools appear after a restart.
- [ ] `docs/` gains a short "Connect sojunote to Claude" how-to with the exact commands you used.

**Ask panel (stretch)**

- [ ] Opens from the command palette. The editor stays responsive during a request.
- [ ] Without `ANTHROPIC_API_KEY`, the panel shows a plain-English message and makes no request.
- [ ] Answers contain clickable `[[Note name]]` citations that open the right note.
- [ ] A citation to a note that was not sent is flagged.
- [ ] Notes in `ai.exclude` are never sent (a test checks the outgoing request).
- [ ] The key appears in no file in the repo, the vault or the settings (search for it).

## Privacy: what leaves your machine, and when

| Feature | What is sent | When | To whom |
|---|---|---|---|
| MCP server itself | Nothing. It is a local process with no network port. | n/a | n/a |
| Claude Code or Desktop *using* the server | Every tool result: search snippets, note text, backlink lists, as part of the conversation | Each time Claude calls a tool (and you approve, if your client asks) | Anthropic, as the model's input |
| Ask panel | Your question plus the selected excerpts and backlink names | Each time you click **Ask** | Anthropic, through the Claude API, with your API key |
| Embeddings (local model) | Nothing, after a one-time model download | Download on first use | Hugging Face (download only) |
| Notes in `ai.exclude` | Never sent by sojunote's AI features | n/a | n/a |

How Anthropic keeps and uses that data is set by Anthropic's own terms and privacy policy. Read
them. This spec does not restate them. The simple rule: **anything an AI tool returns has left
your machine.** Put truly private notes in an excluded folder.

## Out of scope

- AI edits that change or delete existing text, renames or moves.
- Canvases (`.canvas`) and attachments as AI inputs or outputs.
- HTTP or remote MCP transports. Running the server for other people. (The fullstack phase, M13 and M14, may revisit this.)
- Storing chat history in the vault automatically.
- A vector database. Hosted embedding APIs.
- Sending the whole vault to the model in one request.

## Open questions

1. Should `append_to_note` add a heading or timestamp line (for example `## Added by AI, 2026-10-28`) so AI text is easy to spot later?
2. Is a persistent audit log of AI writes wanted (outside `.sojunote/`, which is a disposable cache)? If so, where should it live?
3. Should the Ask panel use the API's citations feature for `document` blocks instead of `[[name]]` citations?
4. Does the Ask panel need its own key binding? None is free in the keymap yet. It would have to be added to `docs/keybindings.md` first.
5. Should `ai.exclude` also hide notes from the app's own search, or only from AI features? (This spec says AI only.)
6. Should `list_recent` also accept a date range ("notes from last week")?
7. Where does the write switch live? [ADR 0005](../decisions/0005-ai-via-mcp.md) gives a `--allow-writes` flag in the client's launch command as an example. This spec uses the `ai.allow_writes` setting. Pick one (or let the flag override the setting) and update both documents.
