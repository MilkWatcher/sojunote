# sojunote documentation

sojunote is a minimalist, keyboard-driven note app that grows into a second brain:
fast text notes, canvas pages, an automatic link graph, and an AI that can read your notes.

These docs describe where the app is now, where it is going, and how building it teaches Python
and fullstack development along the way.

## Read in this order

| # | Document | What it answers |
|---|----------|-----------------|
| 1 | [Vision](01-vision.md) | What sojunote is, what it is not, and the principles behind every decision |
| 2 | [Current state](02-current-state.md) | How `pad.py` works today, piece by piece, and its known issues |
| 3 | [Target architecture](03-architecture.md) | How the code will be organised as it grows, and why |
| 4 | [Feature specs](features/) | One page per feature: behaviour, keybinds, data, acceptance criteria |
| 5 | [Roadmap](05-roadmap.md) | The order features get built, as small milestones |
| 6 | [Curriculum](06-curriculum.md) | The Python and fullstack skill each milestone teaches |
| 7 | [Decisions](decisions/) | Short records of big choices (storage format, GUI toolkit, …) and their reasons |
| — | [Glossary](glossary.md) | Plain-English definitions of every term used here |

## How to use these docs

- **Before starting a feature**, read its spec in [features/](features/). The acceptance criteria
  tell you when you're done.
- **When something feels unclear**, check the [glossary](glossary.md) first.
- **Docs are living.** When the code changes, the doc that describes it changes in the same commit.
