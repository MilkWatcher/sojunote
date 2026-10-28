# Feature: Graph view

## Summary

The graph view draws your vault as a picture. Each note is a dot (a **node**). Each `[[link]]`
between two notes is a line (an **edge**). Notes that link to each other end up close together,
so clusters of related ideas become visible without any manual sorting.

There are two modes:

- **Global graph:** every note in the vault.
- **Local graph:** only the current note and its neighbours, 1 or 2 links away.

The graph is read-only. It never changes a note. All its data comes from the link index built in
M8, which in turn comes from the Markdown files ([ADR 0001](../decisions/0001-markdown-vault.md)).

## Milestone(s)

- **M10 Graph view.** Depends on **M8** (the `LinkIndex`) and **M4** (the PySide6 app shell).
- M10 is large. Build it in this order and stop after any stage with a working feature:

| Stage | What you build | Where |
|-------|----------------|-------|
| 1 | Graph data: nodes, edges, local neighbourhood | `sojunote/core/` (pure Python, tested) |
| 2 | Pure-Python force-directed layout | `sojunote/core/graph_layout.py` (tested) |
| 3 | Static drawing: pan, zoom, click to open, local graph | `sojunote/ui/graph_view.py` |
| 4 | Layout in a background thread, live animation, position cache | `ui/graph_view.py` + `.sojunote/` |
| 5 | Hover highlight, search filter, optional ghost and tag nodes | `ui/graph_view.py` |

Stages 1–3 are the core of M10. Stages 4–5 can slip into a later week without blocking M11.

## User stories

- As a writer, I open the local graph of the note I'm in and see which notes it connects to,
  so I can jump to related ideas.
- As a writer, I open the global graph and spot clusters and orphans (notes with no links), so I
  know where my thinking is dense and where it is thin.
- As a writer, I type part of a note name into the graph's filter and the matching notes stand
  out, so I can find a note's place in the web.
- As a writer with a large vault, I open the graph and can pan and zoom at once, even while the
  layout is still settling.

## Behaviour

### What is a node, what is an edge

| Thing | Shown as | Default |
|-------|----------|---------|
| A note (`*.md` in the vault) | Node, labelled with the note's name (file name without `.md`) | Always on |
| A resolved wikilink from note A to note B | One edge between A and B | Always on |
| An unresolved link `[[Missing]]` (no such note) | A "ghost" node, drawn faded, plus an edge to it | Off (toggle) |
| A tag `#idea` | A tag node, with an edge to every note that has the tag | Off (toggle) |
| An attachment (image, PDF) linked with `![[...]]` | Not shown | Off (out of scope) |

Rules that make the graph predictable:

- **Edges are undirected in the picture.** A→B and B→A draw as one line. The link direction
  still exists in the `LinkIndex`; the graph simply doesn't show arrows.
- **Duplicate links count once.** Linking to B three times from A still draws one edge.
- **Self-links are ignored.** `[[#Heading]]` or a note linking to itself draws nothing.
- **Links inside code are not links.** The M3 parser already skips fenced code and inline code,
  so the graph inherits that.
- **Heading and block links attach to the note.** `[[Note#Section]]` is an edge to `Note`.
- **Embeds count as links** when they point at a note (`![[Other note]]`). They are skipped when
  they point at an attachment.
- **Node size grows with degree** (the number of edges a node has). Use a gentle curve such as
  the square root, so one hub note doesn't dwarf everything.
- **Orphans are shown** in the global graph. A toggle can hide them.
- An **ambiguous** link (two notes share the name) resolves the way the `LinkIndex` resolves it
  (see the links and backlinks spec). The graph does not have its own rules.

### Global vs local graph

- **Global graph:** all notes (plus ghost/tag nodes if enabled).
- **Local graph:** start at the current note. Collect every note reachable by following links
  **in either direction** (outgoing and backlinks) up to the chosen depth.
  - Depth is **1** or **2**. Default 1.
  - The current note is drawn larger and in the accent colour.
  - When you switch to another note tab, the local graph re-centres on that note.
  - If the current tab isn't a note (a canvas, or no tab), the local graph shows a short message
    ("Open a note to see its local graph") instead of an empty canvas.
- **Start with the local graph.** It is small (usually tens of nodes), so it is fast even with a
  slow layout. Build it first; the global graph reuses everything.

### How the layout works: Fruchterman–Reingold, in plain words

A **force-directed layout** treats the graph like a physical system and lets it settle. The
version used here is Fruchterman–Reingold (Fruchterman & Reingold, *Graph Drawing by
Force-Directed Placement*, Software: Practice and Experience 21(11), 1991; summarised at
<https://en.wikipedia.org/wiki/Force-directed_graph_drawing>).

1. **Every pair of nodes pushes apart**, like magnets with the same pole. The closer they are,
   the harder they push. This spreads the graph out.
2. **Every edge pulls its two nodes together**, like a spring. The further apart they are, the
   harder it pulls. This keeps linked notes close.
3. **Cooling.** Each step, add up the pushes and pulls on each node and move it in that direction.
   But never move further than the current **temperature**. Start hot (big moves allowed), and
   lower the temperature every step. Late steps only make small adjustments, so the picture
   settles instead of jittering forever.

The paper's forces use an "ideal distance" `k` (roughly the space each node gets):
repulsion is `k² / d` and attraction is `d² / k`, where `d` is the distance between two nodes.
The benchmark script used for the measurements below uses exactly these forms. A common default
is 50 iterations (networkx's `spring_layout` defaults to `iterations=50`).

Why it is slow: step 1 compares **every pair** of nodes. That is about n²/2 comparisons per
iteration, so doubling the notes makes each iteration about four times slower.

### Measured cost of a pure-Python layout

Naive pure-Python Fruchterman–Reingold, 3 edges per node, on this machine (Python 3.13.14):

| Nodes | One iteration | 50 iterations |
|------:|--------------:|--------------:|
| 250 | 7.6 ms | 0.4 s |
| 500 | 31 ms | 1.6 s |
| 1,000 | 129 ms | 6.5 s |
| 2,000 | 500 ms | 25 s |

5,000 nodes would be roughly 3 s per iteration. That figure is an extrapolation, **not measured**.

What this means for the design:

- **Run the layout in the background.** Above about 500 nodes the layout must run off the UI
  thread (see [performance budget](#performance-budget)). Even at 500 nodes, one iteration
  (31 ms) is longer than one screen frame (16 ms).
- **Animate incrementally.** Show the graph immediately and let it settle on screen: the worker
  sends positions every few iterations and the view moves the nodes.
- **Cache positions** in the vault's disposable cache folder, so the second time you open the
  graph it appears already laid out (see [Data & formats](#data--formats)).
- **Start with the local graph**, which stays small.

### Interactions

| Action | Result |
|--------|--------|
| Drag on empty background | Pans the view |
| Mouse wheel | Zooms around the mouse pointer (there is nothing to scroll in a graph) |
| `Ctrl+=` / `Ctrl+-` | Zoom in / out around the view centre |
| "Fit graph to view" (View menu / command palette) | Zooms so every node is visible |
| Hover a node | That node, its neighbours and the edges between them stay bright; everything else dims. Its label is shown even if labels are hidden at this zoom |
| Click a node | Opens that note in a tab (or switches to its tab if already open). The graph tab stays open |
| Drag a node | Moves it. While held, the layout treats it as fixed; the rest of the graph reacts |
| Click a ghost node | Nothing yet (creating the missing note from the graph is a later idea) |
| Type in the filter box | Notes whose name contains the text (case-insensitive) stay bright; the rest dim. Empty box = no filter |
| Toggles | Global / Local, depth 1 / 2, show ghost nodes, show tags, hide orphans |

Zoom is limited to a sensible range (proposed 0.05× to 4×) so you can't lose the graph by
zooming to nothing.

**Labels.** Showing a text label for every node at every zoom level is cluttered and adds one
graphics item per node. Proposed rule: labels appear when zoomed in past a threshold, and always
for the hovered node and its neighbours. The cost of thousands of label items has **not yet been
measured**.

### Keeping the graph up to date

- When a note is saved, renamed, created or deleted, the `LinkIndex` changes (M8). The graph
  listens for that change, **debounced** (wait until changes stop for about 300 ms, then update
  once).
- Updates are incremental: add or remove only the affected nodes and edges. A new node starts
  next to one of its neighbours (or at a random spot if it has none). Then run a few low-
  temperature iterations so it finds its place without shaking the whole picture.
- If the graph tab is hidden, mark it stale and rebuild when it's shown again. Don't lay out a
  graph nobody is looking at.

### Edge cases

- **Empty vault:** show "No notes yet" instead of an empty canvas.
- **One note, no links:** one node in the middle.
- **Two notes with identical start positions:** the repulsion formula divides by distance. In
  plain Python, dividing by `0.0` raises `ZeroDivisionError`, so guard against `d = 0` (the
  benchmark replaces a zero distance with `1e-9`). The guard alone is not enough: two nodes at
  exactly the same point have no direction to push apart. In a test with only those two nodes,
  they were still stacked after 50 iterations. Give one of them a tiny random nudge.
- **Disconnected clusters** drift apart forever under pure repulsion. Keep them on screen with a
  weak pull towards the centre (networkx has a `gravity` setting for this, used only by its
  `'energy'` method) or by clamping to a frame.
- **Note deleted while its node is hovered or being dragged:** drop the hover/drag state first,
  then remove the node.
- **Layout still running when the tab closes or the vault changes:** stop the worker before
  throwing away the view.

## Keybindings

From [keybindings.md](../keybindings.md) (the single source of truth):

| Key | Action in the graph |
|-----|---------------------|
| `Ctrl+G` | Open the graph view (or switch to it if already open) |
| `Ctrl+W` | Close the graph tab |
| `Ctrl+=` / `Ctrl+-` | Zoom in / out |
| `Ctrl+Tab` / `Ctrl+Shift+Tab` | Next / previous tab |
| `Ctrl+P` | Command palette (Fit graph to view, Reset zoom, toggles) |

Flagged for review. These are listed under "Proposed, awaiting owner review" in keybindings.md,
but they are not part of the keymap yet:

- **`Ctrl+F` focuses the graph's filter box** when the graph tab is active. In a note it means
  "find in note". keybindings.md already gives `Ctrl+F` the "Page decides" scope (one window
  binding that asks the current tab what to do), so the graph only needs to handle it. It must
  not add a second binding. That is the same "one owner per key" rule that prevents pad.py's
  ambiguous-shortcut bugs ([known issue](../known-issues.md#duplicate-format-shortcuts)).
- **`Esc`** to clear the filter box.

## Data & formats

### Graph data (in memory, from core)

The graph view needs only plain Python data from `LinkIndex`:

- a list of node ids (vault-relative note paths such as `Projects/Idea.md`), each with a display
  name and a kind (`note`, `ghost`, `tag`);
- a set of undirected edges, each a pair of node ids, with duplicates and self-links removed.

Building adjacency with plain `dict` and `set` for 5,000 notes and about 20,000 links took
**8 ms** on this machine. No graph library is needed for neighbours, degree or the local graph.

### Position cache

- File: `<vault>/.sojunote/graph-layout.json` (proposed name). The `.sojunote/` folder is a
  disposable cache ([ADR 0004](../decisions/0004-core-ui-split.md)). Deleting it only costs one fresh layout.
- Shape (proposed):

  ```json
  {"version": 1, "positions": {"Projects/Idea.md": [120.5, -40.0], "Inbox.md": [0.0, 0.0]}}
  ```

- Positions are for the **global** graph. The local graph starts from these positions and runs a
  short layout of its own, which is not cached.
- Entries for notes that no longer exist are ignored, and dropped at the next write.
- Write it when a layout finishes (not every frame), using the same atomic save as notes
  (write a temporary file, then `os.replace`).
- If the file is missing or can't be parsed, start from random positions and say so in the
  status bar. Never crash on a bad cache.

## Implementation notes

These are pointers, not a solution. You write the code.

### Split core from UI

- `core/graph_layout.py` takes plain lists (positions, edges) and returns new positions. No Qt.
  That makes it testable with pytest and reusable in the worker thread.
- A shape that suits both a background thread and animation: a function that performs **one**
  iteration, or a generator that yields after each iteration. The caller decides how often to
  publish positions.
- Accept a random seed so tests get the same layout every run.
- The local-graph neighbourhood (breadth-first search to depth 1 or 2) is also pure core code. It
  is a good, small first exercise with sets and a queue.

### Rendering with QGraphicsScene

`QGraphicsScene` holds graphics items; `QGraphicsView` shows a scene with pan and zoom. Measured
on this machine (offscreen platform, whole scene in view, Qt 5.15.2):

| Nodes / edges | How edges are drawn | Build | One full render |
|---------------|--------------------|------:|----------------:|
| 1,000 / 3,000 | one item per edge | 8 ms | 146 ms |
| 5,000 / 15,000 | one item per edge | 38 ms | 3.4 s |
| 5,000 / 15,000 | **all edges in ONE `QPainterPath` item** | — | **437 ms** antialiased, 236 ms without |

Moving all 5,000 node items with `setPos` took 21 ms.

**Lesson: the cost per graphics item dominates, not antialiasing.** So:

- Draw **all edges as one `QGraphicsPathItem`** whose path contains every line (`moveTo` +
  `lineTo` per edge). Rebuild the path when positions change. (How long rebuilding a
  15,000-edge path takes is **not yet measured**; measure it in stage 4.)
- Draw nodes as individual items (they need hover and click), for example
  `QGraphicsEllipseItem`.
- For the hover highlight, don't restyle thousands of items. Dim by changing the pen of the one
  big edge item, and draw the hovered node's edges in a second, small path item on top.
- Numbers on real hardware, with the view only showing part of the scene, will differ. Treat
  the table as a guide, not a promise.

Qt API pointers (Qt 6 docs; the same classes exist in PySide6):

- `QGraphicsScene.setItemIndexMethod()`: the docs say `BspTreeIndex` "is best for static scenes"
  and `NoIndex` "is ideal for dynamic scenes, where many items are added, moved or removed
  continuously" — <https://doc.qt.io/qt-6/qgraphicsscene.html>. While the layout is animating,
  every node moves, so `NoIndex` may be faster; once it settles, `BspTreeIndex` makes hover and
  click lookups faster. Which one wins for this graph is **not yet measured**.
- `QGraphicsView.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)` makes wheel zoom
  centre on the pointer. pad.py already does this for its canvas
  ([pad.py:799](../../pad.py#L799)).
- `QGraphicsView.setDragMode(QGraphicsView.ScrollHandDrag)` gives drag-to-pan.
- `QGraphicsItem.setAcceptHoverEvents(True)` is needed before an item receives hover events.

### Background layout with QThread

- A **QThread** runs code outside the UI thread. Qt's rule: widgets and other GUI classes may
  only be used from the main thread
  (<https://doc.qt.io/qt-6/threads-qobject.html>). So the worker must never touch graphics
  items. It sends **plain data** (a list of `(x, y)` tuples) back with a signal; the UI thread
  applies it with `setPos`.
- In PySide6 a signal is declared with `Signal` from `PySide6.QtCore` (PyQt5 calls it
  `pyqtSignal`, as pad.py does at [pad.py:790](../../pad.py#L790)).
- Make the worker stoppable: check a "stop requested" flag once per iteration. Switching notes in
  the local graph, closing the tab, or changing the vault must stop it.
- Don't flood the UI: publish positions every few iterations or at most about 30 times a second,
  not after every iteration.
- **The GIL.** CPython runs one thread's Python code at a time (the global interpreter lock). A
  pure-Python layout thread therefore shares the interpreter with the UI. The interpreter swaps
  threads regularly (`sys.getswitchinterval()` returned 0.005 s here), so the UI stays
  responsive, but the layout and the UI both run slower than alone. If that's not good enough,
  the options are numpy (below) or a separate process. How responsive the UI feels during a
  5,000-node layout is **not yet measured**.

### networkx and numpy (optional, later)

- networkx is **not installed** here. Its latest release on PyPI is 3.7, which supports Python
  3.13.
- `networkx.spring_layout` is Fruchterman–Reingold (default `iterations=50`). It is **not
  dependency-free**: it always imports numpy, and for 500 or more nodes (its default
  `method='auto'` switches to `'energy'`) it also needs scipy. Neither numpy nor scipy is
  installed. Source:
  <https://networkx.org/documentation/stable/reference/generated/networkx.drawing.layout.spring_layout.html>
  and the networkx 3.7 source.
- **Recommendation:** write the pure-Python version first. It is short, it teaches loops, lists,
  floats and profiling, and it is fast enough for the local graph and small vaults. Add numpy
  later only if your real vault needs it, and keep the pure version as the reference in tests.

### Advanced optimisation: Barnes–Hut

Barnes–Hut groups far-away nodes into one "average" node using a quadtree (a tree that splits
the plane into four squares, again and again). Repulsion from a distant cluster is then computed
once instead of once per node, bringing each iteration from n² down to about n log n
(<https://en.wikipedia.org/wiki/Force-directed_graph_drawing>). It is a good later exercise in
trees and recursion. Don't start here.

### What's tricky

- Guarding the division by zero distance, and keeping disconnected clusters on screen.
- Keeping UI and worker data separate: copy positions, never share mutable lists across threads.
- Rebuilding the edge path from current positions without walking anything you don't need.
- Mapping a click on a node item back to its note path (store the id on the item, e.g. with
  `QGraphicsItem.setData`).

## Performance budget

Targets, based on the measurements above. "Measured" numbers are from this machine; the rest
are goals to check.

| What | Target |
|------|--------|
| Build graph data from `LinkIndex`, 5,000 notes / 20,000 links | < 50 ms (measured 8 ms for the adjacency) |
| Open the graph with cached positions, 5,000 nodes / 15,000 edges | First paint < 500 ms (measured full render 437 ms with one edge item, antialiased) |
| Layout | Off the UI thread above ~500 nodes. The UI never freezes for more than one frame (16 ms) because of layout |
| Animation step (apply positions + rebuild edge path), 5,000 nodes | < 50 ms (measured `setPos` on all nodes: 21 ms; path rebuild not yet measured) |
| Hover highlight | < 16 ms; touch only the hovered node, its neighbours and the small highlight item |
| Edges | Always drawn as one batched path item (plus the small highlight item), never one item per edge |
| Local graph, depth 2, typical note | Laid out and drawn in < 200 ms (not yet measured) |
| Graph refresh after a save | Debounced (~300 ms idle); never on every keystroke |

## Acceptance criteria

Core (pytest, no Qt):

- [ ] Building the graph from a small test vault gives the expected nodes and undirected edges;
      duplicate links and self-links produce no extra edges.
- [ ] Links inside fenced code and inline code create no edges.
- [ ] `[[Note#Heading]]` and `![[Note]]` create an edge to `Note`; `![[image.png]]` does not.
- [ ] Unresolved links produce ghost nodes only when that option is on.
- [ ] Local neighbourhood at depth 1 and depth 2 returns exactly the expected note set,
      following both outgoing links and backlinks.
- [ ] The layout with a fixed seed returns the same positions on every run.
- [ ] After layout, every position is a finite number (no `nan` or `inf`), even when two nodes
      start at the same point.
- [ ] On a test graph of two linked pairs, linked nodes end closer to each other than to the
      other pair.
- [ ] A test proves `core/` imports no Qt module (shared rule from [ADR 0004](../decisions/0004-core-ui-split.md)).

UI (manual or pytest-qt):

- [ ] `Ctrl+G` opens the graph tab; pressing it again with the tab open switches to it rather
      than opening a second one.
- [ ] Clicking a node opens that note (or switches to its existing tab).
- [ ] Wheel and `Ctrl+=` / `Ctrl+-` zoom; dragging the background pans; zoom stays within the
      limits.
- [ ] Hovering a node dims everything except it and its neighbours.
- [ ] Typing in the filter box highlights matching notes; clearing it restores the graph.
- [ ] Local graph re-centres when you switch note tabs, and shows a message on a canvas tab.
- [ ] Saving a note that adds a link makes the new edge appear within about a second, without
      re-laying out the whole graph from scratch.
- [ ] On a generated vault of 2,000 notes the window stays responsive (you can pan and zoom)
      while the layout runs.
- [ ] Closing the graph tab mid-layout stops the worker (no errors in the console, no CPU use
      afterwards).
- [ ] Reopening the graph uses cached positions; deleting `.sojunote/` still works (fresh
      layout).
- [ ] All edges are drawn by one path item (check the scene's item count in a test).

## Out of scope

- Arrows showing link direction.
- Colour groups by folder or tag query (a possible later feature).
- Creating a note by clicking a ghost node.
- Attachments and canvases as graph nodes. (Whether links inside canvases should appear in the
  graph is an open question below.)
- A 3D graph, physics sliders, or saving several named layouts.
- numpy, scipy or networkx as required dependencies.

## Open questions

1. Should `Ctrl+F` focus the graph filter when the graph is active, and should `Esc` clear it?
   Both are proposed in [keybindings.md](../keybindings.md) and need the owner's approval.
2. Is the graph a tab (like Obsidian) or a side panel? This spec assumes a tab for the global
   graph. The local graph might be better as a panel next to the outline.
3. Should text and file nodes on canvases (M11) count as links in the graph?
4. Default depth for the local graph: 1 or 2?
5. Which scene index method is faster for this graph, during and after layout? Measure in
   stage 4.
6. Does a pure-Python layout thread keep the UI smooth enough at 2,000+ nodes, or is a separate
   process or numpy needed? Measure in stage 4.
