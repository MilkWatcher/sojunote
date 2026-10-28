# Curriculum

This is the learning path that runs alongside the [roadmap](05-roadmap.md). Each milestone teaches a
few Python, computer-science or fullstack ideas, and you use them straight away in real code. By the
end you will have built a desktop app, a backend, a small web client and a deployment. More
importantly, you will understand all of it.

Terms in **bold** are defined the first time they appear, and they are all in the
[glossary](glossary.md).

## Contents

- [How lessons work](#how-lessons-work)
- [Where you are starting from](#where-you-are-starting-from)
- [The fullstack map](#the-fullstack-map)
- Milestones: [M0](#m0-warm-up) · [M1](#m1-foundations) · [M2](#m2-vault-core) ·
  [M3](#m3-markdown-parsing-core) · [M4](#m4-new-editor-shell) · [M5](#m5-keyboard-first-editing) ·
  [M6](#m6-outline-sidebar) · [M7](#m7-vault-navigation) · [M8](#m8-links-and-backlinks) ·
  [M9](#m9-vault-search) · [M10](#m10-graph-view) · [M11](#m11-canvas-v2) ·
  [M12](#m12-ai-second-brain) · [M13](#m13-fullstack-i) · [M14](#m14-fullstack-ii)
- [Reference shelf](#reference-shelf)

## How lessons work

The style is **"I write, you guide" from your side: you write the code, and Claude guides.** Claude
explains, sets the task and reviews. Claude does not hand you the finished code. In Claude Code you
can start a lesson with the `professor` skill ("what's next?", "explain X", "review my code").

Every lesson follows the same five steps:

1. **Concept explained.** One idea, in plain words, with a tiny example that is *not* the thing you
   are about to build.
2. **Small task.** A clearly bounded piece of the milestone, with its acceptance criteria.
3. **You write it.** Type it yourself, even when copying an idea from the docs. Run it often.
4. **Review.** Claude reads your code and asks questions before suggesting changes: "what happens
   if the file is empty?", "why this name?" You fix what you agree with.
5. **Reflect.** In two or three sentences, write down what you learned and what surprised you. A
   short note in your own vault is perfect.

Some ground rules:

- **One concept at a time.** If a task needs two new ideas, it gets split into two lessons.
- **Mistakes are expected and useful.** A failing test or a traceback is information, not a
  verdict. Most of the bugs in [known-issues](known-issues.md) are mistakes every developer makes.
  Finding them is how you learn to avoid them.
- **Read the error first.** Before asking for help, read the last line of the traceback and the
  line of *your* code it points to. Say out loud what you think happened.
- **Small steps.** Change a few lines, run, check. Big untested changes are where confusion lives.
- **You can explain every line.** That is part of the
  [definition of done](05-roadmap.md#definition-of-done-every-milestone), not a bonus.

Each milestone section below has:

| Part | What it is for |
|------|----------------|
| **Concepts introduced** | What you'll learn, specifically |
| **Prerequisite check** | Questions to answer *before* starting. If one stumps you, revisit it first |
| **Practice before building** | A small standalone exercise in a scratch folder. It practises the idea, but it is not the milestone's code |
| **You're ready to move on when…** | How to tell you've really got it |
| **Read** | Official references (all links checked) |

## Where you are starting from

You know variables, loops, functions, lists and dicts. **Classes** and **file I/O** (reading and
writing files) are fuzzy, and that's fine: M2 is where both become solid. You have also touched
TypeScript in the collab-poc project, which helps later in M13.

## The fullstack map

A fullstack developer can work on every layer of an app. This table shows which milestones cover
which layer.

| Milestone | Frontend (what the user sees) | Backend (logic and APIs) | Data (storage and queries) | DevOps (tooling, shipping) |
|-----------|-------------------------------|--------------------------|----------------------------|----------------------------|
| M0 Warm-up | Desktop UI bugs in Qt | | | Running and building the exe |
| M1 Foundations | | Packages and modules | | venv, pyproject, pytest, flake8, CI, git |
| M2 Vault core | | Classes, errors | Files, encodings, atomic writes | |
| M3 Markdown parsing | | Parsing, regex, trees | Text formats | Test-driven development |
| M4 Editor shell | Desktop UI: event loop, signals | | Autosave | Benchmarks |
| M5 Keyboard editing | Keyboard UX, command registry | | | UI tests (pytest-qt) |
| M6 Outline | Tree views | | Derived data | |
| M7 Navigation | Search-as-you-type UI | | File watching, imports | |
| M8 Links | Panels | Graph algorithms | Indexes | |
| M9 Search | Results UI | | **SQL, SQLite, full-text search** | |
| M10 Graph view | 2D drawing | Layout algorithm | | Profiling, threads |
| M11 Canvas | Interactive canvas | Command pattern | JSON formats, schemas | |
| M12 AI | | **Protocols, an AI tool server** | Search as AI context | Secrets, environment variables |
| M13 Fullstack I | **Web client: TypeScript, fetch** | **HTTP API: FastAPI, Pydantic** | JSON over HTTP | |
| M14 Fullstack II | Login UI | **Authentication** | **Postgres** | **Docker, HTTPS, deployment, CI/CD** |

---

## M0 Warm-up

You fix five bugs in `pad.py` ([roadmap M0](05-roadmap.md#m0-warm-up)). The skill is reading
someone else's code and making a small, safe change.

**Concepts introduced**

- **Reading a traceback.** A **traceback** is Python's report of where an error happened. Read it
  from the bottom: the last line is the error type and message, and the lines above show the chain
  of calls that led there.
- **`TypeError`** and how a wrapper library checks argument types. PyQt5 tells you exactly which
  types `setBrush` accepts ([`stroke-setbrush-crash`](known-issues.md#stroke-setbrush-crash)).
- **`None` checks** (defensive programming). A function that may return `None` forces every caller
  to check. A small helper can do the check once
  ([`edit-actions-none-editor-crash`](known-issues.md#edit-actions-none-editor-crash)).
- **One object in several places, versus copies.** A `QAction` can sit in a menu *and* a toolbar.
  Two separate actions with the same key cause the ambiguity bug
  ([`duplicate-format-shortcuts`](known-issues.md#duplicate-format-shortcuts)).
- **One owner per responsibility.** Two things both trying to handle Ctrl+Z means neither does
  ([`canvas-undo-shortcut-ambiguous`](known-issues.md#canvas-undo-shortcut-ambiguous)).
- **Initialisation order.** A value computed in `__init__` can be wrong if it depends on something
  set later, such as a stylesheet ([`tab-width-wrong`](known-issues.md#tab-width-wrong)).
- **Comments drift from code.** The comment at [pad.py:299](../pad.py#L299) says 4. The code says 5.

**Prerequisite check**

1. What does `None` mean in Python, and what happens if you call `None.copy()`?
2. In `x = []` then `y = x`, how many lists exist? And after `y = list(x)`?
3. What is `self` inside a method?
4. Where does Python print the error type in a traceback: first line or last?

**Practice before building** (in a scratch folder, not in the repo)

1. Write a function that returns `None` when given an empty list and a number otherwise. Call
   `.bit_length()` on the result with an empty list. Read the traceback and name the line that
   failed. Then add a check so the caller handles `None` gracefully.
2. Make one list and put it into two different dicts. Append to it through the first dict and print
   the second. Then do the same with a copy. Explain the difference in one sentence.

**You're ready to move on when…**

- You can find the line that caused an error from a traceback without help.
- You can explain why two actions with the same shortcut make Qt run neither.
- All five M0 bugs are fixed and you can say *why* each fix works.

**Read**

- [Python tutorial: Errors and Exceptions](https://docs.python.org/3/tutorial/errors.html)
- [Python tutorial: Classes](https://docs.python.org/3/tutorial/classes.html) (sections 9.1–9.3 for now)

---

## M1 Foundations

You set up the project like a professional one ([roadmap M1](05-roadmap.md#m1-foundations)).

**Concepts introduced**

- **Virtual environment (venv).** A private folder of installed packages for one project, so
  projects don't fight over versions. Steps are in [development.md](development.md).
- **Modules and packages.** A **module** is one `.py` file. A **package** is a folder of modules
  with an `__init__.py`. `import sojunote.core.vault` follows the folders.
- **`__main__.py` and `python -m`.** `python -m sojunote` runs the package's `__main__.py`.
- **`pyproject.toml`.** One file that describes the project: name, version, Python version,
  dependencies, and settings for tools such as pytest.
- **pytest basics.** A test is a function named `test_...` that uses `assert`. pytest finds and runs
  them. **Exit codes** matter: 0 means all passed, and 5 means no tests were collected (which is
  why CI fails today).
- **Linting.** **flake8** reads your code without running it and reports style problems and some
  real bugs, such as undefined names.
- **Continuous integration (CI).** GitHub runs your tests and lint on every push.
- **Git branches and pull requests.** Work on a branch, then merge it into `main` through a pull
  request.

**Prerequisite check**

1. What does `import os` actually do? Where does Python look for `os`?
2. What's the difference between `pip install x` and `python -m pip install x`? (Hint: which Python
   gets the package?)
3. What does `assert 1 + 1 == 3` do?
4. What is a git commit, in one sentence?

**Practice before building**

In a scratch folder, make a package called `greet` with `__init__.py` and `__main__.py`, where
`__main__.py` prints a greeting. Run it with `python -m greet`. Add `test_greet.py` with one passing
test and one that fails on purpose. Run `python -m pytest`, read the failure report, then fix it.
Finally, run `python -m pytest` in an empty folder and check that the exit code is 5
(`echo $LASTEXITCODE` in PowerShell).

**You're ready to move on when…**

- You can create, activate and delete a venv without looking it up.
- You can explain what each line of your `pyproject.toml` does.
- You know why CI was failing and what made it green.

**Read**

- [Python tutorial: Modules](https://docs.python.org/3/tutorial/modules.html)
- [Python tutorial: Virtual Environments and Packages](https://docs.python.org/3/tutorial/venv.html)
- [Writing your pyproject.toml](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/)
- [pytest: Get started](https://docs.pytest.org/en/stable/getting-started.html) and
  [exit codes](https://docs.pytest.org/en/stable/reference/exit-codes.html)
- [flake8: Configuring](https://flake8.pycqa.org/en/latest/user/configuration.html)
- [Pro Git book](https://git-scm.com/book/en/v2), chapters 2 and 3
- [GitHub Actions documentation](https://docs.github.com/en/actions)

---

## M2 Vault core

You build the `Vault` class ([roadmap M2](05-roadmap.md#m2-vault-core)). This is where classes and
file I/O stop being fuzzy.

**Concepts introduced**

- **`pathlib.Path`.** Paths as objects: `folder / "note.md"`, `.exists()`, `.suffix`, `.stem`,
  `.iterdir()`, `.glob("*.md")`.
- **`open()` with an explicit encoding.** Always write `encoding="utf-8"`. Without it, Windows may
  use an older code page and garble characters such as ☐ or é. Also the `newline` argument,
  which controls `\n` versus `\r\n`.
- **Context managers and `with`.** `with open(...) as f:` closes the file even if an error happens
  inside the block.
- **Exceptions, and raising your own.** `try` / `except` / `finally`; making a class such as
  `class VaultError(Exception)`; raising with a clear message; *not* swallowing errors with a bare
  `except: pass` (`pad.py` does this in
  [`autosave-silent-except`](known-issues.md#autosave-silent-except)).
- **Classes, `__init__` and methods.** An object holds data (attributes) and the functions that work
  on it (methods). `__init__` sets up the attributes.
- **Dataclasses.** `@dataclass` writes `__init__` and `__repr__` for you, for classes that mostly
  hold fields.
- **Type hints.** `def read(self, name: str) -> str:` documents what goes in and out. Python doesn't
  enforce them, but editors and readers use them.
- **Atomic writes with `tempfile` and `os.replace`.** Write the new content to a temporary file next
  to the target, then swap it into place in one step. A crash halfway leaves either the old file or
  the new one, never half of each. The Python docs promise atomic replacement only on POSIX systems,
  so on Windows treat it as "best effort", and expect `PermissionError` if another program has the
  file open.

**Prerequisite check**

1. What is the difference between a class and an instance?
2. What does `with` guarantee that `f = open(...)` alone does not?
3. What is the difference between `except ValueError:` and a bare `except:`? Why is the bare one
   dangerous?
4. If a program crashes halfway through `f.write(big_text)`, what might be left on disk?

**Practice before building**

1. Write a `Temperature` dataclass with a `celsius: float` field and a method `to_fahrenheit()`.
   Make a custom exception `TooCold(Exception)` and raise it from a function `check(t)` when the
   value is below −273.15. Write three pytest tests, one of which uses `pytest.raises(TooCold)`.
2. Experiment: in a scratch folder, create two empty files `a` and `b`. Try `os.rename("a", "b")`,
   then `os.replace("a", "b")`. On Windows the first raises `FileExistsError` and the second
   succeeds. Write down why that matters for saving.
3. Write a file containing `café ☐` with `encoding="utf-8"`, read it back, and compare. Then try
   reading it with `encoding="cp1252"` and see what goes wrong.

**You're ready to move on when…**

- You can write a small class with `__init__`, two methods and type hints, without looking anything
  up.
- You can explain atomic save step by step, and say what happens if the program crashes at each
  step.
- Your `Vault` tests use `tmp_path` and never touch your real notes.

**Read**

- [Python tutorial: Reading and Writing Files](https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files)
- [Python tutorial: Classes](https://docs.python.org/3/tutorial/classes.html) (all of it now)
- [`pathlib`](https://docs.python.org/3/library/pathlib.html)
- [`dataclasses`](https://docs.python.org/3/library/dataclasses.html)
- [`typing`](https://docs.python.org/3/library/typing.html)
- [`tempfile`](https://docs.python.org/3/library/tempfile.html) and
  [`os.replace`](https://docs.python.org/3/library/os.html#os.replace)
- Glossary: [context manager](https://docs.python.org/3/glossary.html#term-context-manager)
- [pytest: the `tmp_path` fixture](https://docs.pytest.org/en/stable/how-to/tmp_path.html)

---

## M3 Markdown parsing core

You write pure functions that understand a note's structure
([roadmap M3](05-roadmap.md#m3-markdown-parsing-core)).

**Concepts introduced**

- **String methods.** `.splitlines()`, `.startswith()`, `.strip()`, `.lstrip("#")`, `.count()`,
  slicing.
- **The `re` module.** Patterns, `re.compile` (compile once, reuse many times), `search` versus
  `match` versus `fullmatch`, `finditer`, **named groups** (`(?P<target>...)`), and raw strings
  (`r"..."`) so backslashes mean what you think.
- **State machines.** A loop that remembers which "state" it is in, such as "inside a code fence"
  or "outside". That is how the parser ignores `[[links]]` in code.
- **Trees and recursion.** Headings form a tree: an H3 belongs under the H2 above it. A **recursive**
  function calls itself to walk a tree.
- **Comprehensions.** `[x for x in items if ...]`, `{k: v for ...}`, `{x for ...}`. These are short
  forms of loops that build lists, dicts and sets.
- **Test-driven development (TDD).** Write a failing test first, then the code that makes it pass,
  then tidy up. **`@pytest.mark.parametrize`** runs one test with many inputs, which suits a parser
  well.

**Prerequisite check**

1. What does `"## Title".lstrip("#")` return? And `"## Title".lstrip("#").strip()`?
2. What's the difference between a list and a set, and when would you want a set?
3. In regex, what do `^`, `$`, `\s`, `+` and `?` mean?
4. What is the base case of a recursive function, and why does it need one?

**Practice before building**

1. Write a compiled regex with named groups that finds dates like `2026-10-28` in a paragraph and
   returns `year`, `month` and `day`. Test it with `@pytest.mark.parametrize` on at least six
   inputs, including tricky ones: `2026-1-5`, `12026-10-28` and a date inside a word.
2. Write a state machine that reads a Python file and counts how many lines are inside
   triple-quoted strings. (It's a cousin of fence detection, not the same thing.)
3. Write a recursive function that prints a nested dict as an indented tree.

**You're ready to move on when…**

- You can write a regex with a named group and explain each symbol in it.
- Your parser has a test for every edge case listed in the specs, and you wrote the tests before
  the code for at least half of them.
- You can explain why links inside code fences are ignored, and point to the code that does it.

**Read**

- [Regular Expression HOWTO](https://docs.python.org/3/howto/regex.html), then the
  [`re` reference](https://docs.python.org/3/library/re.html)
- [Python tutorial: Data Structures](https://docs.python.org/3/tutorial/datastructures.html)
  (comprehensions, sets, dicts)
- [pytest: parametrizing tests](https://docs.pytest.org/en/stable/how-to/parametrize.html)

---

## M4 New editor shell

You build the first window of the new app in PySide6 ([roadmap M4](05-roadmap.md#m4-new-editor-shell)).

**Concepts introduced**

- **Inheritance and `super()`.** `class Editor(QPlainTextEdit)` gets everything a `QPlainTextEdit`
  does. You override some methods and call `super().method(...)` to keep the original behaviour.
- **The event loop.** `app.exec()` runs a loop that waits for events (keys, clicks, timers) and calls
  your code. If your code takes a long time, the whole window freezes. That is why the
  [performance budgets](03-architecture.md#8-performance-budgets) exist.
- **Signals and slots.** A **signal** is an announcement ("text changed"). A **slot** is any function
  connected to it. In PySide6 you declare your own with `Signal()` (PyQt5 calls it `pyqtSignal`).
- **Closures, lambdas and the late-binding trap.** A lambda made in a loop captures the *variable*,
  not its current value, so every lambda sees the last value. `pad.py` avoids this with the
  default-argument trick at [pad.py:1288](../pad.py#L1288):
  `a.triggered.connect(lambda _, c=hex_c: self.set_text_color(c))`. `c=hex_c` freezes the value at
  the moment the lambda is made. The `_` takes the `checked` argument that `triggered` sends.
- **Debouncing with a single-shot timer.** Restart a short timer on every keystroke, and do the work
  only when it finally fires. That gives one save after you stop typing, not one per key.
- **Syntax highlighting one block at a time.** `QSyntaxHighlighter.highlightBlock` sees one line, and
  remembers state (such as "inside a code fence") between lines with block states.

**Prerequisite check**

1. If `class B(A)` overrides `greet()`, how can `B.greet` still run `A`'s version?
2. Why does a `while True:` loop inside a button handler freeze the window?
3. What does this print: `fs = [lambda: i for i in range(3)]; print([f() for f in fs])`?
4. What's the difference between calling a function and passing it (`f()` versus `f`)?

**Practice before building**

1. Run the lambda snippet from question 3 (it prints `[2, 2, 2]`). Fix it with the default-argument
   trick so it prints `[0, 1, 2]`. Then read the Python FAQ entry linked below.
2. In a scratch PySide6 script, make a window with a `QLineEdit` and a `QLabel`. The label should
   show the text in upper case, but only 500 ms after you stop typing. Use one single-shot `QTimer`.
   Print a line each time the work actually runs, to prove it's debounced.

**You're ready to move on when…**

- You can explain what happens, step by step, between pressing a key and the file being saved.
- You can say which of your methods run on every keystroke, and why each is cheap.
- Your benchmark shows that the 20,000-line note opens in under 500 ms.

**Read**

- [Qt for Python documentation](https://doc.qt.io/qtforpython-6/) and its
  [tutorials](https://doc.qt.io/qtforpython-6/tutorials/index.html)
- [Signals and Slots](https://doc.qt.io/qtforpython-6/tutorials/basictutorial/signals_and_slots.html)
- [`QPlainTextEdit`](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QPlainTextEdit.html),
  [`QSyntaxHighlighter`](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QSyntaxHighlighter.html),
  [`QTimer`](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QTimer.html)
- [Considerations](https://doc.qt.io/qtforpython-6/considerations.html) (PySide6 differences,
  including enums)
- Python FAQ: [Why do lambdas defined in a loop with different values all return the same result?](https://docs.python.org/3/faq/programming.html#why-do-lambdas-defined-in-a-loop-with-different-values-all-return-the-same-result)
- [Python tutorial: Inheritance](https://docs.python.org/3/tutorial/classes.html#inheritance)

---

## M5 Keyboard-first editing

You add the keymap and the editing commands ([roadmap M5](05-roadmap.md#m5-keyboard-first-editing)).

**Concepts introduced**

- **Dictionaries as registries.** One dict maps a command id to its key and function. Registering a
  key twice raises an error. That turns `pad.py`'s silent ambiguity bug into a loud failure.
- **Commands as data.** Menus, keys and the command palette (M7) all read from the same registry.
- **`QTextCursor` and edit blocks.** A cursor can select and change text. Wrapping a change in
  `beginEditBlock()` and `endEditBlock()` makes it **one** undo step.
- **Pure helpers plus thin UI.** The rule "turn `## Title` into `### Title`" is a pure function on a
  string (M3), so it's easy to test. The UI only finds the line and applies the result.
- **UI testing with pytest-qt.** The `qtbot` fixture presses keys and checks the result. Shortcuts
  only fire in the *active* window, so tests must activate it
  ([architecture §9](03-architecture.md#9-testing-strategy)).

**Prerequisite check**

1. How do you check whether a key is already in a dict before adding it?
2. What should happen when the same command is registered twice: silently overwrite, or raise? Why?
3. If a command changes three lines, how many times should Ctrl+Z have to be pressed to undo it?

**Practice before building**

1. Write a tiny command-line calculator: a dict registry maps `"add"`, `"sub"` and `"mul"` to
   functions, and a `register(name, func)` function raises `ValueError` on a duplicate name. Read a
   line like `add 2 3` and dispatch it. Test the duplicate case.
2. In a scratch PySide6 window, make a `QPlainTextEdit` and a button that **reverses** the current
   line. Make it one undo step with an edit block. Press Ctrl+Z once to check.

**You're ready to move on when…**

- Your keymap test fails if anyone (including you) binds a key twice.
- Each heading and formatting command is one undo step, and a test proves it.
- You can explain why the pure "change the heading level" function lives in `core`, not `ui`.

**Read**

- [`QTextCursor`](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QTextCursor.html)
- [`QAction`](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QAction.html) and
  [`QShortcut`](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QShortcut.html)
- [pytest-qt documentation](https://pytest-qt.readthedocs.io/en/latest/)
- [keybindings.md: Why one registry](keybindings.md#why-one-registry)

---

## M6 Outline sidebar

You show the note's headings as a live tree ([roadmap M6](05-roadmap.md#m6-outline-sidebar)).

**Concepts introduced**

- **Tree widgets.** `QTreeWidget` holds `QTreeWidgetItem`s, and each can have children. You can
  store extra data (such as a line number) on an item.
- **Model and view.** The heading tree from M3 is the *model* (the data). The tree widget is the
  *view* (how it looks). Rebuild the view from the model; never treat the view as the source of
  truth.
- **Debouncing, again.** The outline rebuilds about 300 ms after typing stops, not on every key.
- **Stale references.** A stored line number can be wrong after an edit above it. Rebuild before
  jumping, or store something that moves with the text.

**Prerequisite check**

1. Given a flat list of `(level, title)` pairs, how would you find each heading's parent?
2. What does "source of truth" mean, and which is the source of truth for the outline?
3. Why is rebuilding the outline on every keystroke a bad idea on a 20,000-line note?

**Practice before building**

Write a scratch PySide6 window with a `QTreeWidget` built from a nested dict, such as a folder
structure. When you click an item, print its full path ("docs / features / canvas"). Use recursion
to build the tree.

**You're ready to move on when…**

- The outline updates after you stop typing, and you can show it doesn't rebuild per key.
- Clicking a heading always lands on the right line, even right after editing above it.

**Read**

- [`QTreeWidget`](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QTreeWidget.html)
- [outline-sidebar spec](features/outline-sidebar.md)

---

## M7 Vault navigation

You add the file panel, quick switcher, command palette, file watching and the legacy import
([roadmap M7](05-roadmap.md#m7-vault-navigation)).

**Concepts introduced**

- **Fuzzy matching and ranking.** "qs" should match "quick switcher". A simple version checks that
  the letters appear in order, then ranks the results by a score you design.
- **Reusing a registry.** The command palette lists the commands from M5's keymap. No second list.
- **File-system events.** `QFileSystemWatcher` reports changes made by other programs. Measured on
  this machine (with PyQt5): it is not recursive, a burst of writes gives fewer or extra signals
  than writes, and a deleted file stops being watched
  ([qt.md findings, summarised in the vault spec](features/vault-and-files.md)).
- **Conflicts.** When a file changes on disk while you have unsaved edits, there are two versions.
  Decide explicitly; never overwrite silently.
- **One-off migrations.** The legacy import reads old `.html` files and writes new `.md` files. It
  never edits the originals.

**Prerequisite check**

1. How would you check that the letters of `"qs"` appear in order in `"quick switcher"`?
2. If two events arrive 5 ms apart for the same file, how do you handle them once?
3. What could go wrong if the app reloads a file the moment it changes, while you're typing in it?

**Practice before building**

1. Write `matches(query, name)` (letters in order, case-insensitive) and `score(query, name)`. Sort
   a list of 20 made-up note names for three queries and check the order feels right.
2. In a scratch folder, run a `QFileSystemWatcher` on a temporary directory and print every signal.
   Then create a file, edit it 20 times quickly, create a subfolder with a file inside, and delete a
   file. Compare what you see with the list above.

**You're ready to move on when…**

- You can explain what your fuzzy score rewards and why.
- You can describe what the app does in each external-change case in the spec.

**Read**

- [`QFileSystemWatcher`](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QFileSystemWatcher.html)
- [vault-and-files spec](features/vault-and-files.md)

---

## M8 Links and backlinks

You build the `LinkIndex`, Ctrl+Click and the backlinks panel
([roadmap M8](05-roadmap.md#m8-links-and-backlinks)).

**Concepts introduced**

- **Graphs as dicts of sets.** A **graph** is things (nodes) and connections (edges). `out_links =
  {"A": {"B", "C"}}` means A links to B and C. **Backlinks** are the same graph reversed.
- **Big-O notation.** A way to describe how work grows with input size. Checking `x in a_list` is
  O(n), because it may look at every item. `x in a_set` is O(1) on average. With 5,000 notes this
  difference matters.
- **Keeping two views in sync.** When a note changes, remove its old links from *both* dicts before
  adding the new ones.
- **`collections.defaultdict`.** A dict that creates a default value (here an empty set) the first
  time a key is used.
- **Name resolution rules.** `[[Note]]` must find exactly one file, or be reported as ambiguous or
  unresolved.

**Prerequisite check**

1. What does `{1, 2} | {2, 3}` give? And `{1, 2} - {2}`?
2. What's the Big-O of looking up a key in a dict?
3. If A links to B, and you rename B, what has to change?

**Practice before building**

1. Model "who follows whom" for six people as a dict of sets. Write `followers_of(person)` by
   building the reverse dict once. Then write "people within two hops" of someone.
2. Time `x in big_list` against `x in big_set` for 100,000 items with `time.perf_counter()`. Write
   down the numbers.

**You're ready to move on when…**

- You can explain why backlinks are a reversed dict, and what goes wrong if you update only one
  side.
- You can state the Big-O of updating the index after one note changes.

**Read**

- [`collections.defaultdict`](https://docs.python.org/3/library/collections.html#collections.defaultdict)
- [Python tutorial: Sets](https://docs.python.org/3/tutorial/datastructures.html#sets)
- [`time.perf_counter`](https://docs.python.org/3/library/time.html#time.perf_counter)
- [links-and-backlinks spec](features/links-and-backlinks.md)

---

## M9 Vault search

You build full-text search with SQLite ([roadmap M9](05-roadmap.md#m9-vault-search)).

**Concepts introduced**

- **SQL.** A language for asking questions of tables: `CREATE TABLE`, `INSERT`, `SELECT ... WHERE`,
  `UPDATE`, `DELETE`.
- **`sqlite3`.** Python's built-in module for SQLite, a database stored in one file. No server is
  needed. FTS5 works in the Python on this machine (SQLite 3.50.4).
- **Parameterised queries.** Pass values with `?` placeholders, never with f-strings. An f-string lets
  a note title such as `'); DROP TABLE notes; --` become part of your SQL. This attack is called
  **SQL injection**.
- **Transactions.** Group several changes so they all happen or none do. In `sqlite3`, `with conn:`
  commits on success and rolls back on error.
- **Full-text search (FTS5).** A special index for finding words fast, ranking results (`bm25`) and
  making snippets (`snippet()`).
- **Caches.** The index can always be rebuilt from the files, so deleting it is safe
  ([ADR 0004](decisions/0004-core-ui-split.md)).

**Prerequisite check**

1. What's the difference between a table, a row and a column?
2. Why is `f"SELECT * FROM notes WHERE title = '{title}'"` dangerous?
3. If the app crashes halfway through re-indexing 100 notes, what state should the index be in?

**Practice before building**

1. In an in-memory database (`sqlite3.connect(":memory:")`), make a `recipes` table, insert five
   rows with `?` placeholders, and query them. Then try the injection string above with an
   f-string *and* with a placeholder, and compare.
2. Create an FTS5 table with three short texts, search it with `MATCH`, and print `snippet()`
   output.

**You're ready to move on when…**

- Every SQL statement in your code uses placeholders, and you can explain why.
- You can delete `.sojunote/index.db` and show the app rebuilds it with the same results.

**Read**

- [`sqlite3`](https://docs.python.org/3/library/sqlite3.html), especially
  [placeholders](https://docs.python.org/3/library/sqlite3.html#sqlite3-placeholders)
- [SQL as understood by SQLite](https://www.sqlite.org/lang.html) and
  [transactions](https://www.sqlite.org/lang_transaction.html)
- [SQLite FTS5](https://www.sqlite.org/fts5.html)
- [search spec](features/search.md)

---

## M10 Graph view

You lay out and draw the note graph ([roadmap M10](05-roadmap.md#m10-graph-view)).

**Concepts introduced**

- **Vectors and simple physics.** A position is an `(x, y)` pair. Force-directed layout pushes all
  nodes apart and pulls linked nodes together, step by step, until things settle.
- **Algorithm cost in practice.** The simple layout compares every pair of nodes: O(n²) per step.
  Measured in pure Python here: about 31 ms per step at 500 nodes and 500 ms at 2,000
  ([graph-view spec](features/graph-view.md)).
- **Profiling.** `time.perf_counter()` for quick timings, and `cProfile` to find *which* function
  is slow. Measure before optimising.
- **Threads.** Run slow work off the UI thread so the window stays responsive. Only the UI thread
  may touch widgets, so results come back through a signal.
- **Drawing many things cheaply.** In Qt, the cost per graphics item dominates. Drawing all edges as
  one path is much faster than one item per edge (measured in the spec).

**Prerequisite check**

1. How do you compute the distance between two points?
2. If one step costs O(n²) and n doubles, how much slower is a step?
3. Why can't a background thread simply set a widget's text?

**Practice before building**

1. Simulate three points joined by springs: each step, move every point a little toward the points
   it's connected to. Print the positions over 50 steps and watch them settle.
2. Write a deliberately slow function, such as a naive prime counter. Run it under
   `python -m cProfile -s cumtime script.py` and find the hot spot.
3. Run that slow function in a `threading.Thread` while the main thread prints a counter every
   0.1 s, so you can see both run.

**You're ready to move on when…**

- You can explain the layout in plain words and point to the line that makes it O(n²).
- The window stays responsive while a 2,000-node graph lays out.

**Read**

- [`profile` and `cProfile`](https://docs.python.org/3/library/profile.html)
- [`threading`](https://docs.python.org/3/library/threading.html)
- [`QThread`](https://doc.qt.io/qtforpython-6/PySide6/QtCore/QThread.html)
- [`QGraphicsView`](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QGraphicsView.html)
- [Force-directed graph drawing](https://en.wikipedia.org/wiki/Force-directed_graph_drawing)
  (overview)
- [graph-view spec](features/graph-view.md)

---

## M11 Canvas v2

You rebuild the canvas on JSON Canvas ([roadmap M11](05-roadmap.md#m11-canvas-v2)).

**Concepts introduced**

- **JSON and serialisation.** **Serialising** turns objects into text (or bytes) that can be saved,
  and deserialising turns them back. `json.dumps` and `json.loads`.
- **Schemas.** A **schema** is the agreed shape of the data: which fields, which types, which are
  required. JSON Canvas 1.0 is a schema you didn't write, so you follow it exactly (integer
  coordinates, nodes in ascending z-order).
- **Round-trip testing.** Save, then load, should give back exactly what you started with. `pad.py`
  fails this for card stacking order
  ([`canvas-zorder-flips`](known-issues.md#canvas-zorder-flips)).
- **The Command pattern.** Each user action becomes an object with `redo()` and `undo()`. An undo
  stack is a list of these. `pad.py` already has three (`AddItemCmd`, `RemoveItemCmd`,
  `MoveItemCmd`, from [pad.py:624](../pad.py#L624)).
- **Coordinate systems.** Scene coordinates versus view coordinates, and converting between them
  when you zoom and pan.
- **Converters.** Reading an old format and writing a new one, and reporting anything that couldn't
  be carried across.

**Prerequisite check**

1. Which Python types can `json.dumps` handle directly? What happens with a `set`?
2. What does "round trip" mean for a file format?
3. How would you undo "move card from (10, 10) to (200, 50)"?

**Practice before building**

1. Write a `Shape` dataclass (kind, x, y) and functions to save a list of shapes to JSON and load it
   back. Write a round-trip test that compares before and after.
2. Build a tiny undo stack for a shopping list: `AddItem` and `RemoveItem` command classes, each with
   `redo()` and `undo()`, and an `UndoStack` with `push`, `undo` and `redo`. Test that undo, undo,
   redo gives the right list.

**You're ready to move on when…**

- Your canvas files open in another JSON Canvas app, or at least validate against the spec by your
  own tests.
- Every canvas action can be undone, and you can explain how the stack works.

**Read**

- [`json`](https://docs.python.org/3/library/json.html)
- [JSON Canvas 1.0 spec](https://jsoncanvas.org/spec/1.0/)
- [`QUndoStack`](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QUndoStack.html) and
  [`QUndoCommand`](https://doc.qt.io/qtforpython-6/PySide6/QtGui/QUndoCommand.html)
- [`QGraphicsScene`](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QGraphicsScene.html)
- [Command pattern](https://refactoring.guru/design-patterns/command) (illustrated explanation)
- [canvas spec](features/canvas.md)

---

## M12 AI second brain

You build an MCP server so Claude can use your vault ([roadmap M12](05-roadmap.md#m12-ai-second-brain)).

**Concepts introduced**

- **Protocols and APIs.** A **protocol** is an agreed way for two programs to talk. **MCP** (Model
  Context Protocol) lets an AI app call *tools* that your program offers. Your server talks over
  standard input and output (**stdio**).
- **Decorators.** `@mcp.tool()` above a function registers it. A **decorator** is a function that
  takes a function and returns a (possibly wrapped) function. You've used `@dataclass` already.
- **Type hints that drive schemas.** The MCP library reads your function's parameter types and
  docstring to describe the tool to the AI. Good hints and docstrings make the AI use the tool
  correctly.
- **Version awareness.** In the `mcp` package version 2 the class is `MCPServer`
  (`from mcp.server import MCPServer`). Older tutorials use `FastMCP`, the version 1 name. Always
  check which version a tutorial is for.
- **Security: path traversal.** A request for `../../secrets.txt` must not escape the vault.
  Resolve the path first, then check it is still inside the vault.
- **Environment variables and secrets.** API keys come from the environment (`os.environ`), never
  from code or git.

**Prerequisite check**

1. What does a decorator do to the function under it?
2. What does `Path("vault/../x").resolve()` return, roughly? Why does that matter here?
3. Why must an API key never be committed to git, even in a private repo?

**Practice before building**

1. Write a decorator `@logged` that prints the function name and arguments on each call. Apply it to
   two functions.
2. Use `typing.get_type_hints` and `inspect.signature` to print the parameter names and types of a
   function you wrote. This is how libraries build schemas from your code.
3. In a scratch folder, try `Path(base, name).resolve()` for names such as `note.md`, `../x`,
   `sub/../note.md` and an absolute path. Predict each result before running it.
4. Read `os.environ.get("MY_NAME", "unknown")`, then set `$env:MY_NAME = "..."` in PowerShell and
   run it again.

**You're ready to move on when…**

- You can explain each tool's permissions, and why writes only ever add.
- You have a test that tries to escape the vault and fails safely.

**Read**

- Glossary: [decorator](https://docs.python.org/3/glossary.html#term-decorator)
- [`inspect`](https://docs.python.org/3/library/inspect.html) and
  [`typing.get_type_hints`](https://docs.python.org/3/library/typing.html#typing.get_type_hints)
- [`pathlib.Path.resolve`](https://docs.python.org/3/library/pathlib.html#pathlib.Path.resolve) and
  [`PurePath.is_relative_to`](https://docs.python.org/3/library/pathlib.html#pathlib.PurePath.is_relative_to)
- [`os.environ`](https://docs.python.org/3/library/os.html#os.environ)
- [Model Context Protocol](https://modelcontextprotocol.io/), the
  [Python SDK docs](https://py.sdk.modelcontextprotocol.io/), and
  [connecting local servers](https://modelcontextprotocol.io/docs/develop/connect-local-servers)
- [Claude Code: MCP](https://code.claude.com/docs/en/mcp)
- [OWASP: Path Traversal](https://owasp.org/www-community/attacks/Path_Traversal)
- [ai-second-brain spec](features/ai-second-brain.md) and [ADR 0005](decisions/0005-ai-via-mcp.md)

---

## M13 Fullstack I

You serve the vault over HTTP and read it in a browser ([roadmap M13](05-roadmap.md#m13-fullstack-i)).

**Concepts introduced**

- **HTTP.** Browsers and servers talk in **requests** (a method such as `GET` or `POST`, a path,
  headers, and sometimes a body) and **responses** (a status code such as 200 or 404, headers, and a
  body).
- **REST and JSON APIs.** URLs name things (`/notes/{name}`), methods say what to do, and the bodies
  are JSON.
- **FastAPI.** A Python web framework. You write functions with type hints, and it handles the
  routing, validation and API docs.
- **Pydantic.** Classes that describe and validate data shapes, similar to dataclasses with checks.
  FastAPI uses them for request and response bodies.
- **Async basics.** `async def` and `await` let one server process wait on many slow things (network,
  disk) at once. You need to know when it matters, not master it.
- **TypeScript `fetch`.** The browser calls your API with `fetch`, then shows the JSON.
- **Same code, new front door.** Your `core` package runs unchanged inside the server.

**Prerequisite check**

1. What do status codes 200, 404 and 500 mean?
2. What's the difference between `GET` and `POST`?
3. What does `await` do, in one sentence?
4. In TypeScript, what is the type of `fetch(url)`'s result before you `await` it?

**Practice before building**

1. Make a scratch FastAPI app with `GET /add?a=1&b=2` that returns `{"sum": 3}`, and a `POST /todos`
   that takes a Pydantic model and returns it with an id. Open the generated docs page. Write two
   tests with the test client.
2. From a plain HTML page with a `<script type="module">`, `fetch` your `/add` endpoint and show the
   result. Read the browser's developer-tools Network tab to see the request and response.

**You're ready to move on when…**

- You can describe what happens, from browser to server and back, when the web client searches.
- Every endpoint has a test, and you can explain each status code it returns.

**Read**

- [MDN: An overview of HTTP](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview)
- [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/), starting with
  [first steps](https://fastapi.tiangolo.com/tutorial/first-steps/); then
  [testing](https://fastapi.tiangolo.com/tutorial/testing/) and
  [async](https://fastapi.tiangolo.com/async/)
- [Pydantic documentation](https://pydantic.dev/docs/validation/latest/get-started/)
- [`asyncio`](https://docs.python.org/3/library/asyncio.html) (reference; the FastAPI async page is
  the friendlier start)
- [MDN: Using the Fetch API](https://developer.mozilla.org/en-US/docs/Web/API/Fetch_API/Using_Fetch)
- [TypeScript handbook](https://www.typescriptlang.org/docs/handbook/intro.html) and
  [Vite guide](https://vite.dev/guide/)

---

## M14 Fullstack II

You make the web side safe for real users and deploy it ([roadmap M14](05-roadmap.md#m14-fullstack-ii)).

**Concepts introduced**

- **Authentication versus authorisation.** **Authentication** is "who are you?" (login).
  **Authorisation** is "what may you do?" (permissions). collab-poc today lets the client choose its
  own role with `?role=`, so it has neither ([collaboration](features/collaboration.md)).
- **Sessions and tokens.** Two ways for a server to remember that you logged in: a session id in a
  cookie, or a signed token sent with each request.
- **Password hashing.** Never store passwords, only a slow, salted hash. OWASP's cheat sheet
  recommends algorithms such as Argon2id and scrypt. Python's standard library has
  `hashlib.scrypt`, and `secrets` for random salts and tokens.
- **Relational databases (Postgres).** A database server for data shared by many users, with
  **migrations**: versioned scripts that change the schema step by step.
- **Docker.** Package the app and its dependencies into an **image**, and run it as a
  **container**, the same way on your machine and on a server.
- **Deployment, HTTPS and secrets.** Put the container on a server, serve it over HTTPS, and keep
  secrets in the server's environment, never in git.
- **CI/CD.** **Continuous delivery** extends CI: after tests pass, the pipeline also builds (and
  maybe deploys) the app.

**Prerequisite check**

1. Why is storing `sha256(password)` not good enough?
2. What's the difference between a Docker image and a container?
3. What's the difference between authentication and authorisation, with one example each from
   sojunote?
4. Where should a database password live in production?

**Practice before building**

1. Hash a password with `hashlib.scrypt` and a random salt from `secrets.token_bytes`. Store the
   salt and the hash, and write `verify(password, salt, hash)`. Use `secrets.compare_digest` for
   the comparison. Test a right and a wrong password.
2. Write a `Dockerfile` for a three-line Python script, then build and run it. Then run Postgres in
   Docker, connect with `psql`, and create and query one table.

**You're ready to move on when…**

- You can explain your login flow from the password typed to the protected request.
- `git log -p` contains no secrets, and you can show where each secret really lives.
- The deployed app works over HTTPS, and you can redeploy it from a clean checkout.

**Read**

- [FastAPI: Security](https://fastapi.tiangolo.com/tutorial/security/)
- [OWASP Password Storage Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html)
- [`hashlib.scrypt`](https://docs.python.org/3/library/hashlib.html#hashlib.scrypt) and
  [`secrets`](https://docs.python.org/3/library/secrets.html)
- [PostgreSQL tutorial](https://www.postgresql.org/docs/current/tutorial.html)
- [Docker: Get started](https://docs.docker.com/get-started/) and
  [FastAPI in containers](https://fastapi.tiangolo.com/deployment/docker/)
- [GitHub Actions documentation](https://docs.github.com/en/actions)

---

## Reference shelf

These are the official starting points. Every link above was checked on 2026-10-28.

| Topic | Where |
|-------|-------|
| Python, from the start | [The Python Tutorial](https://docs.python.org/3/tutorial/index.html) |
| Python standard library | [Library reference](https://docs.python.org/3/library/index.html) |
| Python on Windows | [Using Python on Windows](https://docs.python.org/3/using/windows.html) |
| Style | [PEP 8](https://peps.python.org/pep-0008/) |
| Qt for Python (PySide6) | [doc.qt.io/qtforpython-6](https://doc.qt.io/qtforpython-6/) |
| Testing | [pytest](https://docs.pytest.org/en/stable/getting-started.html), [pytest-qt](https://pytest-qt.readthedocs.io/en/latest/) |
| SQLite | [sqlite.org/lang.html](https://www.sqlite.org/lang.html), [FTS5](https://www.sqlite.org/fts5.html) |
| FastAPI | [fastapi.tiangolo.com/tutorial](https://fastapi.tiangolo.com/tutorial/) |
| Git | [Pro Git](https://git-scm.com/book/en/v2) |
| The web platform | [MDN Web Docs](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview) |
