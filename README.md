# TeX Diff Viewer

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
![Platform: Windows | macOS | Linux](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey)

**Compare two LaTeX documents side by side and see every difference at a
glance**: changed lines, the exact changed words inside them, and the section
each change belongs to. Written for researchers revising papers, theses and
reports: check what a co-author changed, prepare a list of changes for
referees, or compare a manuscript with its previous submission.

![TeX Diff Viewer comparing two versions of a LaTeX document](docs/screenshot.png)

## Features

- **Side-by-side view** of the old (left) and new (right) document with line
  numbers. Both columns scroll together and stay aligned.
- **Line and word highlighting**: modified, deleted and added lines are
  coloured, and inside modified lines the exact changed text is marked. The
  comparison understands LaTeX: commands such as `\section` or `\alpha`,
  words, numbers and symbols are compared as units.
- **List of changes** with line numbers and the enclosing `\section` /
  `\subsection` title. Jump between changes with **F7** and **Shift+F7**.
- **Selected-change pane**: the old and new text of the current change,
  wrapped, so that long LaTeX paragraphs (one line per paragraph) can be read
  in full.
- **Ignore whitespace**, **ignore `%` comments** and **show only the changes**
  with a few lines of context.
- **Export to HTML**: a standalone side-by-side report to share or archive.
- **latexdiff PDF**: one click runs [latexdiff](https://ctan.org/pkg/latexdiff)
  and pdflatex to produce the classic marked-up PDF (deleted text in red,
  new text in blue), if latexdiff is installed.
- Single-file Windows executable; also runs from source on Windows, macOS and
  Linux. No dependencies beyond the Python standard library.

## Getting started

### Windows executable

Download `TeX Diff Viewer.exe` from the
[Releases](https://github.com/a-kaplun-mphys/Latex-difference-viewer/releases)
page and run it; no installation is needed. You can also drag two `.tex`
files onto the executable to compare them.

### From source (Windows, macOS, Linux)

Requires Python 3.10 or newer with Tkinter (included in the standard Windows
and macOS installers; on Debian/Ubuntu install `python3-tk`).

```bash
git clone https://github.com/a-kaplun-mphys/Latex-difference-viewer.git
cd Latex-difference-viewer
python main.py                                  # choose the files in the window
python main.py examples/old.tex examples/new.tex  # try the example documents
```

### Install with pip

```bash
pip install git+https://github.com/a-kaplun-mphys/Latex-difference-viewer.git
tex-diff-viewer old.tex new.tex
```

## Usage in brief

1. **File > Open left (old)** and **File > Open right (new)**, or pass both
   files on the command line. The last two files are reopened next time.
2. Read the coloured columns, or pick a change from the list on the left.
   **F7** / **Shift+F7** move to the next / previous change.
3. Optionally hide whitespace or comment changes, export an HTML report, or
   create a latexdiff PDF.

| Colour | Meaning |
|---|---|
| yellow line | modified line |
| red line (left) | line only in the old document (deleted) |
| green line (right) | line only in the new document (added) |
| grey row | placeholder opposite an added or deleted line |
| dark red / dark green text | the exact text removed / inserted within a line |

The full manual, including the latexdiff setup and troubleshooting, is in
[docs/USER_GUIDE.md](docs/USER_GUIDE.md). It is also available in the
application under **Help > User guide**.

## Building the Windows executable

Double-click `build_exe.cmd` (or run it in a terminal). It creates a virtual
environment `.venv`, installs [PyInstaller](https://pyinstaller.org), runs
the unit tests and writes `dist\TeX Diff Viewer.exe`, including the licence,
credits and user guide. See [CONTRIBUTING.md](CONTRIBUTING.md) for
development details.

## How it works

The documents are first aligned line by line with Python's
[`difflib.SequenceMatcher`](https://docs.python.org/3/library/difflib.html),
optionally after removing whitespace differences and `%` comments. Inside
each pair of modified lines, LaTeX-aware tokens (control sequences, words,
numbers, single symbols) are aligned again to find the exact changed
characters. Pairs of lines that have little in common are marked as rewritten
as a whole. The section of each change is found from the nearest preceding
sectioning command.

## Limitations

- The comparison is line based. Re-wrapping a paragraph shows every affected
  line as modified; writing one sentence per line gives the clearest results.
- Moved blocks of text are shown as a deletion plus an addition.
- `\input` / `\include` files are compared separately (the latexdiff PDF
  follows them with `--flatten`).

## Contributing

Bug reports and suggestions are welcome via
[GitHub issues](https://github.com/a-kaplun-mphys/Latex-difference-viewer/issues).
See [CONTRIBUTING.md](CONTRIBUTING.md) and the [changelog](CHANGELOG.md).

## Citing

If this tool is useful in your work, you can cite it using the metadata in
[CITATION.cff](CITATION.cff) (GitHub shows a "Cite this repository" button).

## Credits and licence

TeX Diff Viewer is written by
[Aleksandr Kaplun](https://a-kaplun-mphys.github.io/) and released under the
[MIT License](LICENSE). It builds on Python, Tkinter and difflib, and can call
latexdiff by Frederik Tilmann; see [CREDITS.md](CREDITS.md) for all
acknowledgements and third-party licences.
