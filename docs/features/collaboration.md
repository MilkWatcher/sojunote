# Collaboration (collab-poc)

- **Status:** Experimental. Not on the critical path until M14.
- **Facts checked:** 2026-10-28, by reading `C:\Users\iphon\collab-poc` (package.json, `src/`, `index.html`, `vite.config.ts`) and [pad.py](../../pad.py).

## Summary

`collab-poc` is a separate TypeScript prototype in `C:\Users\iphon\collab-poc`. It lets several
people edit one shared text at the same time, with roles and "suggestion" edits that an editor
accepts or rejects. The legacy app `pad.py` can show it in a tab.

It proves the *sync idea* works. It is not safe or durable yet: **anyone can claim any role** and
**the text is lost when the server stops**. The [vision](../01-vision.md) lists real-time
multi-user editing as a core feature among its non-goals for now. This page records what exists today and lists what M14
would need to make it real.

New terms (also in the [glossary](../glossary.md)):

- **CRDT (conflict-free replicated data type):** a data structure that several copies can edit independently and that always merges to the same result.
- **Yjs:** a JavaScript CRDT library. A `Y.Doc` is one shared document. `Y.Text` is shared text inside it.
- **WebSocket:** a two-way connection between browser and server that stays open, so either side can send messages at any time.
- **Authentication:** proving *who* you are. **Authorisation:** deciding what that person may do. collab-poc has authorisation rules (roles) but no authentication.

## Milestone(s)

- **None before M14.** M14 (Fullstack II) covers authentication, persistence, deployment, and revisiting real-time collaboration.
- **Legacy bugs** in how `pad.py` starts the server (below) are known issues. They can be fixed in the legacy app if the Collab tab gets in the way of daily use. They are not on the M0 list.

## User stories

These are for M14. Nothing here is promised earlier.

1. As the owner, I share one note with a friend. We both type in it and see each other's changes live.
2. As the owner, I give a reader "suggester" rights. Their edits appear as suggestions that I accept or reject.
3. As the owner, I restart the server and the shared note is still there, and it matches the `.md` file in my vault.
4. As a visitor without an account, I cannot read or change anything.

## Behaviour

### What collab-poc is today

| Part | What it does | Where |
|---|---|---|
| Package | `collab-poc` 0.1.0, ES modules. Dependencies: `yjs ^13.6.18` and `ws ^8.18.0`. Dev tools: TypeScript, Vite, Vitest. | `package.json` |
| Scripts | `test` (vitest), `dev` and `build` (Vite, building into `dist-web/` with relative paths so it loads from `file://`), `server` (`npx tsx src/start.ts`). `tsx` is not a listed dependency, so `npx` must fetch it or find a global copy. | `package.json`, `vite.config.ts` |
| Server | One Node `http` server plus a `ws` WebSocket server on the same port (`PORT` env var, default 3000). It holds **one** authoritative `Y.Doc` for everyone; the text is `getText('content')`. | `src/server.ts`, `src/start.ts` |
| Sync protocol | Binary messages with a 1-byte type prefix: `INIT=0` (full state on connect), `UPDATE=1` (an incremental change), `RESYNC=2` (rejected: here is the true state). | `src/_proto.ts`, `src/server.ts` lines 96–121 |
| Roles | `viewer` (every edit rejected), `suggester` (accepted only if the "clean view" stays the same, which means only marked suggestions), `editor` and `admin` (any edit; can accept or reject suggestions). | `src/enforcement.ts` |
| Suggestion API | `POST /suggestion/:id/accept` and `POST /suggestion/:id/reject` with JSON body `{ "role": ... }`. Anything else gets a 404 JSON reply. | `src/server.ts` lines 63–90 |
| Web client | Vite page (`index.html`, `src/web/*.ts`). The user types a server URL (default `ws://localhost:3000`), **picks a role from a drop-down**, and clicks Connect. | `index.html` lines 215–230, `src/web/main.ts` |
| Tests | 4 Vitest files: comments, enforcement, integration, suggestions. | `test/` |

**The two gaps that matter most:**

1. **No authentication.** The server takes the role from the connection's query string,
   `url.searchParams.get('role')` (`server.ts` line 98), and from the JSON body of the suggestion
   API (line 74). The client chooses both. Anyone who can reach the port can claim `admin`.
2. **No persistence.** `authDoc` lives only in memory. `src/` contains no file writes and no
   database (checked with grep). Stopping the server loses the document.

**Two smaller facts worth knowing:**

- The server serves **no web page**. A browser `GET /` gets the 404 JSON reply. The client must come from `dist-web/` (a file) or from the Vite dev server.
- There is one document for all clients. There is no idea of "which note".

### How pad.py embeds it today

| Step | What happens | Code |
|---|---|---|
| Import | `QWebEngineView` is imported if PyQtWebEngine is installed. This sets `_WEBENGINE`. | [pad.py:31](../../pad.py#L31) |
| Paths | `_COLLAB_DIR = ~/collab-poc`, `_COLLAB_INDEX = ~/collab-poc/dist-web/index.html` | [pad.py:37](../../pad.py#L37) |
| Start-up | Every `Pad` window's `__init__` calls `_start_collab_server()`, whether or not you ever open a Collab tab. | [pad.py:1212](../../pad.py#L1212) |
| Server start | If `npx` is on PATH and `src/start.ts` exists, it runs `Popen([npx, 'tsx', start.ts])` with output sent to `DEVNULL` and `CREATE_NO_WINDOW` on Windows. Failures are swallowed. | [pad.py:1477](../../pad.py#L1477) |
| New-tab dialog | A **Collab** button appears only if WebEngine is available *and* `dist-web/index.html` exists. | [pad.py:1422](../../pad.py#L1422) |
| `CollabTab` | A 26 px status bar with a reload button, plus a `QWebEngineView`. Without WebEngine, it shows "PyQtWebEngine is not installed". | [pad.py:1086](../../pad.py#L1086) |
| Page load | Loads `dist-web/index.html` through `file://` if it exists. Otherwise it falls back to `http://localhost:3000`, which, as shown above, returns a 404 JSON reply, not the client. In practice the fallback is reached only if `dist-web` disappears after the tab opened (Reload). | [pad.py:1137](../../pad.py#L1137) |
| Shutdown | `closeEvent` calls `_stop_collab_server()` *first* (terminate, wait 3 s, kill), then asks about unsaved tabs. | [pad.py:1823](../../pad.py#L1823), [pad.py:1494](../../pad.py#L1494) |

**Known issues** (full write-ups in [known issues](../known-issues.md); see also [Current state](../02-current-state.md)):

- [`collab-server-orphan`](../known-issues.md#collab-server-orphan): on Windows, `npx` is the batch file `npx.CMD`. The real process tree is `cmd.exe → node (npx) → cmd.exe → node (tsx) → node (start.ts)`, and `terminate()` and `kill()` reach only the top `cmd.exe`. The research run confirmed that all three `node.exe` processes kept running and kept the port after `terminate()`. The next launch then fails with `EADDRINUSE`, invisibly (the output goes to `DEVNULL`), and a Collab tab talks to the stale orphan. Verified cleanup: `taskkill /PID <pid> /T /F`.
- [`new-window-garbage-collected`](../known-issues.md#new-window-garbage-collected): File > New Window creates a `Pad` without keeping a reference to it ([pad.py:1539](../../pad.py#L1539)). Python's cyclic garbage collector later destroys it at an unpredictable moment, with no close event, so its own collab server is never stopped. Each extra window also starts another server.
- [`closeevent-order-and-ignored-save`](../known-issues.md#closeevent-order-and-ignored-save): because the server is stopped before the unsaved-changes prompt, pressing **Cancel** leaves the app open with its server dead for the rest of the session. (The same handler also ignores whether Save worked. That is the more serious, data-loss half of this issue.)

## Keybindings

None. The [keymap](../keybindings.md) has no collaboration bindings, and none are planned before
M14. In `pad.py` a Collab tab is opened from the "+" new-tab dialog.

## Data & formats

- **On the wire:** Yjs binary updates, each prefixed with one type byte (see the table above). The suggestion API uses JSON.
- **On disk:** nothing. That is the persistence gap.
- **Relation to the vault:** none today. A shared document is not a note.

## Implementation notes: what "making it real" needs (M14 learning topics)

These are learning topics with pointers, not a design. Each is a good M14 lesson.

| Topic | Today | What to learn and build |
|---|---|---|
| **Authentication** | Role comes from `?role=` and the JSON body | Real identity (sessions or tokens) checked by the server on the WebSocket handshake and on every HTTP call. The server, not the client, decides the role, from a stored list of who may do what to which document. |
| **Persistence** | In-memory `Y.Doc` only | Save the document state (Yjs can encode the whole state as one binary update) on a timer and on shutdown, and load it at start. Start with a file, then move to Postgres when there are several users (M14). Write with the atomic-save pattern from M2. |
| **Many documents** | One global `authDoc` | One `Y.Doc` per shared note, chosen by an id in the connection URL, then checked against the user's permissions. Unload idle documents from memory. |
| **Mapping a `Y.Doc` to a vault note** | No link | Decide who is the source of truth while a note is shared. The [vault decision](../decisions/0001-markdown-vault.md) says files are. One approach: the `.md` file seeds the `Y.Text`, and the server writes the merged text back to the file after a quiet period. Hard parts: a local edit in sojunote while others type (conflict), and suggestion marks, which have no Markdown form. Treat this as the main open design problem. |
| **Process lifecycle** (if the desktop app still starts a local server) | Started at every launch through `npx.CMD`, orphaned on exit | Start only when the first Collab tab opens. Start `node` directly or kill the whole tree. Log to a file instead of `DEVNULL`. Start it once per app, not once per window. |
| **Serving the client** | Server serves no page | Serve the built client from the same origin, or from the M13 web app, so the browser and the server agree on one URL. |
| **Deployment** | localhost only | Docker, HTTPS and `wss://`, and secrets kept out of the repo (all M14). |

**Scaling note (from reading `enforcement.ts` lines 38–53):** for every update from a
`suggester`, `validateUpdate` copies the *entire* document into a scratch `Y.Doc` and computes the
clean view twice. That work grows with document size on every keystroke from a suggester. It is
fine for a demo. Measure it before using it on long notes. No measurement exists yet.

## Performance budget

None while this is experimental. If the work resumes in M14, set targets then: for example, the
time for an edit to reach another client on localhost, and the server's memory per open
document. Measure first.

## Acceptance criteria

For the M14 revisit. None of these apply before M14.

- [ ] A client that connects without valid credentials is rejected at the WebSocket handshake. Sending `?role=admin` has no effect.
- [ ] The suggestion API ignores any role in the request body and uses the authenticated user's role.
- [ ] After a server restart, a shared document's text is the same as before the restart (automated test).
- [ ] Two different notes can be shared at once without their text mixing.
- [ ] A shared note's text ends up in its `.md` file in the vault, and the file passes the M2 atomic-save tests.
- [ ] Closing the desktop app leaves no `node.exe` process listening on the collab port. (Check with `Get-NetTCPConnection -LocalPort <port> -State Listen` in PowerShell.)
- [ ] The existing Vitest suite still passes, with new tests for authentication and persistence.

## Out of scope

- Anything collaborative before M14.
- Shared canvases.
- Offline editing with later merge across devices (Yjs makes it possible, but it is not planned).
- Comments UI beyond what collab-poc already has.

## Open questions

1. While a note is shared, should the desktop editor edit the shared `Y.Text` directly, or lock the note locally?
2. How should suggestion marks be stored when a shared note is written back to Markdown: drop them, or keep them in a sidecar file?
3. Should the collab server become part of the M13 FastAPI backend (Python has Yjs ports, not researched) or stay a separate Node service?
4. Should the legacy `pad.py` stop auto-starting the server now, to avoid the orphan problem until M14?
