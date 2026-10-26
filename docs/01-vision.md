# Vision

## One sentence

sojunote is the note app you reach for first: it opens instantly, stays out of your way, and quietly
turns everything you write into a connected, searchable second brain that you and your AI can both use.

## Who it's for

Right now, one person: its builder. sojunote is a daily tool *and* the project used to learn
Python and fullstack development. Every feature is chosen to be useful and to teach something.

## The four pillars

### 1. Write: a fast, minimal editor
- A dark, quiet interface. No clutter on screen that you didn't ask for.
- **Keyboard-first.** Change the current line's heading level with a keybind and never touch the mouse
  to structure a document.
- **Outline sidebar.** A collapsible panel shows the document's headings as a tree. Click to jump,
  and it updates as you type.
- Stays fast on long documents. Typing never stutters.

### 2. Arrange: canvas pages (like Milanote)
- A page type that is an infinite board instead of a line of text.
- Cards, images, freehand drawing, and connections between them.
- Cards can point at real notes, so the canvas and the notes are one system rather than two apps.

### 3. Connect: an automatic link graph (like Obsidian)
- Linking is just typing `[[Another note]]`.
- The app keeps track of every link with no manual upkeep, so backlinks ("what links here?") and a
  visual **graph of all notes** are always up to date.

### 4. Think: an AI second brain
- Notes are stored in a form an AI can read, search and cite.
- Ask questions across everything you've written ("what did I decide about X?") and get answers that
  point back to the notes they came from.
- The AI only reads and writes notes when you allow it.

## Principles

These settle arguments. When two options compete, pick the one that honours these better.

1. **Your notes are plain files you own.** Notes are Markdown files in a normal folder (a *vault*).
   They open in any text editor, back up with any tool, and outlive this app.
   See [decisions/0001-markdown-vault.md](decisions/0001-markdown-vault.md).
2. **Fast by default.** Work done on every keystroke must not grow with the size of the document.
   Expensive work (re-indexing, graph layout) happens in the background or on demand.
3. **Minimal surface, deep keyboard.** Features hide until needed. Everything common has a keybind.
4. **Never lose a word.** Saves are safe even if the app crashes halfway through. Errors are shown,
   never swallowed silently.
5. **Small, understood steps.** Each change is small enough that its author can explain every line.
   A feature isn't done until it is understood.

## Non-goals (for now)

Saying no keeps the project finishable.

- Mobile apps.
- Real-time multi-user editing as a core feature. The existing collab prototype stays an experiment
  until the core is solid.
- A plugin system.
- Pixel-perfect WYSIWYG word processing (page layout, columns, print styling).

## What "done" looks like

sojunote has succeeded when:

- It's the app you open by default for every note, every day.
- A new idea can be captured, linked and found again in seconds.
- Its builder can explain how every part of it works and could rebuild any part without help.
