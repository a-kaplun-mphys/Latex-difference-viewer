# TeX Diff Viewer

A small desktop tool to compare two LaTeX documents side by side and highlight
every difference, with a single-file Windows executable.

## Features

- **Side-by-side view** of the old (left) and new (right) file with line
  numbers. Both sides scroll together and stay aligned: a deleted or added line
  is shown opposite an empty grey row.
- **Line highlighting**: modified lines (yellow), lines only in the left file
  (red), lines only in the right file (green).
- **Word-level highlighting** inside modified lines: the exact changed text is
  marked (darker red on the left, darker green on the right). The comparison
  is LaTeX-aware: commands such as `\section`, words, numbers and symbols are
  compared as units. Lines that were completely rewritten are marked as a whole.
- **List of changes** with the line numbers and the section (`\section`,
  `\subsection`, ...) each change is in. Click an entry, or use **F7** /
  **Shift+F7** (or the Next/Previous buttons) to jump between changes.
- **Selected-change pane** under the two columns: the old (`-`) and new
  (`+`) lines of the selected change, wrapped so that long LaTeX paragraphs
  are fully readable, with the changed words highlighted. Selecting a change
  also scrolls both columns sideways to its first changed word.
- Options: **Ignore whitespace**, **Ignore % comments**, **Only changes**
  (hides unchanged lines except three lines of context around each change).
- **Export HTML**: a standalone side-by-side report to share or print.
- **latexdiff PDF**: runs `latexdiff` and `pdflatex` to produce the classic
  marked-up PDF (deleted text red and struck out, new text blue). Requires a
  TeX distribution with latexdiff on `PATH` (MiKTeX or TeX Live; on Windows
  latexdiff also needs Perl, e.g. Strawberry Perl). The file
  `<new>_diff.tex` is written next to the new file so that figures and the
  bibliography are found.
- Remembers the last two files and the options between sessions
  (`%APPDATA%\TeXDiffViewer\settings.json`).

## Run from source

Python 3.10 or newer with Tkinter (included in the standard Windows installer):

```powershell
python main.py                     # choose the files in the window
python main.py old.tex new.tex     # open two files directly
```

Keys: **F7** next change, **Shift+F7** previous change, **F5** reload the files
(after editing them elsewhere), **Ctrl+O** open the left file, **Ctrl+Shift+O**
open the right file. Text can be selected and copied (Ctrl+C).

## Build the executable (Windows)

Double-click `build_exe.cmd` (or run it in a terminal). It creates `.venv` if
needed, installs PyInstaller, runs the unit tests and builds
`dist\TeX Diff Viewer.exe`. The executable can be copied anywhere; you can
also drag two `.tex` files onto it to compare them.

## Project layout

```
main.py                      entry point
texdiff/diff_engine.py       comparison logic (no GUI): alignment, word diff, HTML
texdiff/latexdiff_runner.py  latexdiff + pdflatex/bibtex
texdiff/app.py               Tkinter user interface
tests/test_diff_engine.py    unit tests (python -m unittest discover -s tests -t .)
build_exe.cmd                one-step Windows build
```
