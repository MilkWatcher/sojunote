# 0005 — Connect AI through an MCP server first

- **Status:** Proposed — awaiting owner review
- **Date:** 2026-10-26

## Context

Pillar 4 of the [vision](../01-vision.md) is an AI second brain: ask questions across all your notes
and get answers that point back to the notes they came from. The AI only reads and writes notes when
you allow it.

Three ways to get there were researched (details in the research note `tech.md`, section 5):

**1. An MCP server.** **MCP** (Model Context Protocol) is an open standard that lets an AI app (such as
Claude Desktop or Claude Code) call **tools** that another program offers. A tool is a named function
with typed arguments, such as `search_notes(query)`. The AI app starts the server and talks to it over
**stdio** (the program's standard input and output).

- Python package: `mcp`, latest **2.3.0** (uploaded 2026-10-02), needs Python 3.10+
  ([PyPI](https://pypi.org/pypi/mcp/json)).
- **Important:** in mcp 2.x the server class is **`MCPServer`**: `from mcp.server import MCPServer`.
  The name `FastMCP` belongs to version 1. Importing `mcp.server.fastmcp` in 2.x deliberately raises
  an error that says FastMCP "was renamed to MCPServer". Many tutorials online still show the v1 name.
  (Verified by reading the 2.3.0 wheel source.)
- `MCPServer` has `.tool()`, `.resource()` and `.prompt()` decorators and `run(transport="stdio")`
  (stdio is the default). Verified in the source, but **an MCP server has not been run on this
  machine yet**.
- Claude Code adds a server with `claude mcp add <name> -- <command> [args...]`
  ([docs](https://code.claude.com/docs/en/mcp)). Claude Desktop reads
  `%APPDATA%\Claude\claude_desktop_config.json` on Windows
  ([docs](https://modelcontextprotocol.io/docs/develop/connect-local-servers)).

**2. Call the Claude API from inside the app** with the `anthropic` package (latest **2.3.0**,
2026-10-23, Python 3.10+, [PyPI](https://pypi.org/pypi/anthropic/json)). The app would have its own
"Ask" panel. It needs an API key, which must be read from the environment (`ANTHROPIC_API_KEY`), never
written in code.

**3. Embeddings and RAG.** **Embeddings** turn text into lists of numbers so that similar meanings
are close together; **RAG** (retrieval-augmented generation) finds the closest notes and gives them
to the AI. A common local model, all-MiniLM-L6-v2, makes 384-number vectors, but the
`sentence-transformers` library needs PyTorch (the Windows wheel alone is 124 MB). A pure-Python
cosine-similarity search over 5,000 × 384 vectors took **92 ms** per query on this machine, so no
vector database is needed at first.

The vault already gives the AI something good to work with: plain Markdown files
([ADR 0001](0001-markdown-vault.md)), keyword search with SQLite FTS5 (verified working, SQLite
3.50.4), and the link index. All three are in `core` ([ADR 0004](0004-core-ui-split.md)).

## Options considered

| Option | Good | Bad |
|--------|------|-----|
| **MCP server over `core`** | No AI code inside the app; works with Claude Desktop and Claude Code now; small (a few tool functions over existing core code); teaches "backend" ideas (an API contract, typed inputs, permissions) with no web stack | Needs a Claude app to talk to; the AI's answers appear in that app, not in sojunote |
| In-app assistant with the `anthropic` SDK | Answers appear next to your notes | API key handling, cost, streaming UI, prompt design, all at once; duplicates what Claude apps already do well |
| Embeddings + RAG first | Finds notes by meaning, not just words | Large dependencies (PyTorch); index to keep in sync; unknown whether keyword search is actually insufficient |

## Decision

1. **First (M12): an MCP server**, `sojunote/ai/mcp_server.py`, built with `mcp` v2 (`MCPServer`) and
   running over stdio. It is a thin layer over `core`; it contains no note logic of its own.
   Suggested tools (final list in the AI feature spec):

   | Tool | Reads or writes |
   |------|-----------------|
   | `search_notes(query)` | Reads (FTS5 search) |
   | `read_note(name)` | Reads |
   | `list_backlinks(name)` | Reads (link index) |
   | `create_note(name, text)` | **Writes** |
   | `append_to_note(name, text)` | **Writes** |

2. **Later (M12 stretch): an in-app "Ask" panel** using the `anthropic` SDK, built on the same core
   functions as the MCP tools.

3. **Embeddings only if keyword search proves insufficient** in daily use. If they come, start with
   the pure-Python cosine search (92 ms over 5,000 notes) before adding a vector database.

4. **Permission model: AI writes require explicit user permission.**
   - Read tools are available whenever the server runs.
   - Write tools are **off by default**. They are enabled only by an explicit user setting (for
     example a `--allow-writes` flag in the server's launch command, which the user types into their
     Claude config themselves).
   - The first write tools only **create** or **append**. No overwrite, rename or delete.
   - Every write goes through `Vault`'s atomic save and is logged (which tool, which file, when).
   - Claude apps may also ask before running a tool; sojunote does not rely on that.

## Consequences

- **Tool descriptions are part of the product.** The AI chooses tools by their names, docstrings and
  argument types, so these must be clear and exact.
- **Never print to stdout in the server.** For stdio servers, "Writing to stdout will corrupt the
  JSON-RPC messages and break your server" ([MCP docs](https://modelcontextprotocol.io/docs/develop/build-server)).
  Log to a file or stderr.
- **Two programs share one vault.** The desktop app and the MCP server can run at the same time. The
  app notices notes the server writes through its file watcher
  ([architecture 5.5](../03-architecture.md#55-a-file-changes-outside-the-app)). Both may touch
  `index.db`; who updates the cache is an open question for M12.
- **Pin `mcp` to 2.x** in `pyproject.toml`, because v1 and v2 differ in naming.
- **The MCP server needs no Qt** and can be tested with plain pytest by calling the tool functions
  directly.
- **Answers point back to notes** because the tools return note names and snippets the AI can cite.
- **Not yet verified:** running an `MCPServer` on this machine, and connecting it to Claude Code and
  Claude Desktop. Both are M12 tasks.
