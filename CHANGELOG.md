# Changelog

All notable changes to this project are documented in this file. The format
follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the
project uses [semantic versioning](https://semver.org/).

## [1.0.0] - 2026-12-17

First public release.

### Added

- Side-by-side comparison of two LaTeX files with synchronised scrolling and
  aligned rows.
- Line highlighting (modified, deleted, added) and LaTeX-aware word-level
  highlighting inside modified lines.
- List of changes with line ranges and enclosing section titles; navigation
  with F7 / Shift+F7.
- Selected-change pane with wrapped old and new text.
- Options to ignore whitespace and `%` comments, and to show only changes with
  context.
- Standalone HTML export of the comparison.
- latexdiff PDF generation (latexdiff, pdflatex, BibTeX) with selectable math
  markup.
- Help menu with user guide, keyboard shortcuts, licences and credits, and an
  About dialog.
- Remembered files and options between sessions.
- Example documents, unit tests, one-step Windows build (`build_exe.cmd`) with
  version information, and `pyproject.toml` for installation with pip.
