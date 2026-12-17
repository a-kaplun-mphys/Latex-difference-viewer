# TeX Diff Viewer: User guide

Version 1.0.0

TeX Diff Viewer compares two versions of a LaTeX document and shows them side
by side, with every difference highlighted. This guide describes all
functions of the application.

## Contents

1. [Opening documents](#1-opening-documents)
2. [Reading the comparison](#2-reading-the-comparison)
3. [Moving between changes](#3-moving-between-changes)
4. [The selected-change pane](#4-the-selected-change-pane)
5. [Comparison options](#5-comparison-options)
6. [Exporting an HTML report](#6-exporting-an-html-report)
7. [Creating a latexdiff PDF](#7-creating-a-latexdiff-pdf)
8. [Keyboard shortcuts](#8-keyboard-shortcuts)
9. [Settings](#9-settings)
10. [Tips for LaTeX documents](#10-tips-for-latex-documents)
11. [Troubleshooting](#11-troubleshooting)

## 1. Opening documents

The **left** column is the old (original) version and the **right** column
the new (revised) version. To open them:

- **File > Open left (old)...** (Ctrl+O) and **File > Open right (new)...**
  (Ctrl+Shift+O), or the two buttons at the left of the toolbar;
- on the command line: `python main.py old.tex new.tex`, or
  `"TeX Diff Viewer.exe" old.tex new.tex`;
- on Windows, by dragging two files onto the executable (the order in which
  Windows passes them decides which file goes on the left; use **Swap** if
  needed).

**Swap** exchanges the two documents. **Reload** (F5) reads both files again,
for example after you have edited one of them in your LaTeX editor. The
application remembers the last two files and opens them at the next start.

Any text file can be compared (`.tex`, `.sty`, `.cls`, `.bib`, ...). Files
are read as UTF-8, and as Latin-1 if they are not valid UTF-8.

## 2. Reading the comparison

Both columns show their file with line numbers. They always have the same
number of rows and scroll together, so corresponding lines stay side by side.

| Appearance | Meaning |
|---|---|
| yellow line | modified line (present in both versions, but different) |
| red line in the left column | line only in the old version (deleted) |
| green line in the right column | line only in the new version (added) |
| grey row | placeholder opposite an added or deleted line |
| dark red text (left) | text removed from a modified line |
| dark green text (right) | text inserted into a modified line |
| blue line numbers | the currently selected change |

Inside modified lines the comparison works on LaTeX-aware units: control
sequences (`\section`, `\alpha`, `\%`), words, numbers and single symbols. A
change of `\alpha` to `\beta` is therefore marked as one replaced command,
not as changed letters. If two paired lines have little in common, the whole
line is marked instead of many scattered fragments.

The status bar shows the total number of changes, the number of modified,
deleted and added lines, the length of both files, and which change is
selected.

Text can be selected and copied with Ctrl+C; the columns themselves are read
only.

## 3. Moving between changes

The **Changes** list on the left contains one entry per block of consecutive
changed lines, for example

```
  5. modified L 189 | R 191  The Hamiltonian formulation
 16. deleted  L 503-507 | R -  Planar system derivation
 26. added    L - | R 559-564  Geometric picture
```

Each entry gives the kind of change, the line range in the left (`L`) and
right (`R`) file (`-` when the block exists on one side only), and the title
of the `\section`, `\subsection`, etc. that contains the change. The entry
background uses the same colours as the columns.

Click an entry, use **Next** / **Previous** in the toolbar, or press **F7** /
**Shift+F7** to move between changes. The view scrolls so that the change is
near the top of the window, and both columns scroll sideways to the first
changed text if it lies beyond the visible width.

## 4. The selected-change pane

Below the two columns, the selected change is shown again with long lines
wrapped:

- lines of the old version start with `-` (red background),
- lines of the new version start with `+` (green background),
- the changed text is highlighted as in the columns.

This makes long LaTeX paragraphs, which are often a single line in the
source, readable without horizontal scrolling. The divider above the pane can
be dragged to make it larger or smaller.

## 5. Comparison options

The options are in the toolbar and in the **View** menu. Changing an option
compares the documents again immediately.

- **Ignore whitespace**: differences only in spaces, tabs or indentation are
  ignored. Within modified lines, whitespace is not highlighted.
- **Ignore % comments**: LaTeX comments (from an unescaped `%` to the end of
  the line) are removed before comparing, so lines that differ only in their
  comments count as equal. An escaped `\%` is kept as text.
- **Only changes**: unchanged text is hidden except for three lines of
  context around each change. Hidden parts are shown as
  `... n unchanged lines ...`.

The ignore options affect what counts as a change; the lines are still shown
exactly as they are in the files.

## 6. Exporting an HTML report

**File > Export HTML...** (or the **Export HTML...** button) saves the
comparison as a single, self-contained HTML file with the same colours,
which can be opened in any browser, e-mailed or printed. If **Only changes**
is switched on, the report contains only the changes with three lines of
context; otherwise it contains the complete documents.

## 7. Creating a latexdiff PDF

[latexdiff](https://ctan.org/pkg/latexdiff), by Frederik Tilmann, creates a
LaTeX document in which deleted text is shown in red and struck out and new
text in blue and underlined. Compiled, it gives a PDF that is often sent to
co-authors, editors and referees.

**File > latexdiff PDF...** opens a dialog that:

1. runs `latexdiff --flatten old.tex new.tex` and saves the result as
   `<new>_diff.tex` **next to the new file**, so that figures, the
   bibliography and `\input` files are found;
2. if **Compile PDF** is ticked, runs `pdflatex`, `bibtex` (when the document
   has a bibliography) and `pdflatex` twice more, giving `<new>_diff.pdf`;
3. shows the output of all commands in the log and offers to open the result.

The **Math markup** option is passed to latexdiff:

| Value | Effect |
|---|---|
| `whole` (default here) | any change inside an equation marks the whole equation: the old one struck out, the new one added; the most robust choice |
| `coarse` | changes inside an equation are marked in larger pieces (latexdiff's own default) |
| `fine` | changes inside an equation are marked as precisely as possible; may fail to compile with complex math |
| `off` | no markup inside equations; only the new version of each equation is shown |

### Requirements

latexdiff and pdflatex must be installed and on the `PATH`:

- **Windows with MiKTeX**: install the `latexdiff` package with the MiKTeX
  Console. latexdiff is a Perl script, so Perl is needed too, for example
  [Strawberry Perl](https://strawberryperl.com/).
- **TeX Live** (Windows, macOS, Linux): latexdiff is included in the full
  installation; otherwise install it with `tlmgr install latexdiff`. On
  Linux, the distribution package (e.g. `latexdiff` on Debian/Ubuntu) also
  works.

The dialog says whether latexdiff was found. The comparison view, list of
changes and HTML export do not need latexdiff or a TeX installation.

### If the PDF fails to compile

- Try **Math markup** `coarse` or `off`; markup inside complicated equations
  or TikZ code is the most common cause.
- Check the log in the dialog and `<new>_diff.log` next to the file.
- Make sure the new document itself compiles in the same folder.

## 8. Keyboard shortcuts

| Keys | Action |
|---|---|
| F7 | next change |
| Shift+F7 | previous change |
| F5 | reload both files |
| Ctrl+O | open the left (old) file |
| Ctrl+Shift+O | open the right (new) file |
| Ctrl+C | copy the selected text |
| Mouse wheel | scroll both columns |
| Shift + mouse wheel | scroll both columns sideways |

The list is also available under **Help > Keyboard shortcuts**.

## 9. Settings

The last two files and the two ignore options are saved when the application
is closed, in

- Windows: `%APPDATA%\TeXDiffViewer\settings.json`
- macOS / Linux: `~/.config/TeXDiffViewer/settings.json`

Delete this file to return to the initial state.

## 10. Tips for LaTeX documents

- **One sentence per line.** The comparison is line based. If a paragraph is
  re-wrapped by an editor, every line of it changes. Writing each sentence on
  its own line keeps differences small and precise.
- **Compare versions from git.** Save an older version to a file, for example
  `git show HEAD~3:paper.tex > old.tex`, and compare it with the current
  `paper.tex`.
- **Documents split into several files** (`\input`, `\include`) are compared
  file by file in the viewer. The latexdiff PDF combines them automatically.
- **Comment-only edits.** Switch on **Ignore % comments** to hide notes and
  commented-out text when you want to see only changes to the output.

## 11. Troubleshooting

| Problem | Solution |
|---|---|
| "latexdiff was not found" | Install latexdiff and Perl (see section 7) and restart the application so that the new `PATH` is used. |
| "MiKTeX could not find the script engine 'perl'" | latexdiff is installed but Perl is not. Install [Strawberry Perl](https://strawberryperl.com/) (64-bit .msi, default options), then restart the application. If the error remains, run **Tasks > Refresh file name database** in the MiKTeX Console, or sign out of Windows and back in. |
| The whole document is marked as changed | The two files may use different line endings or encodings, or one was re-wrapped. Try **Ignore whitespace**. |
| Accented characters look wrong | Save both files as UTF-8. |
| The executable is reported by antivirus software | Single-file executables built with PyInstaller are sometimes flagged falsely. Build it yourself from source with `build_exe.cmd`, or run `python main.py`. |

Please report other problems on the
[issue tracker](https://github.com/a-kaplun-mphys/Latex-difference-viewer/issues),
if possible with two small files that show the problem.
