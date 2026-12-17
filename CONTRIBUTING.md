# Contributing

Thank you for your interest in improving TeX Diff Viewer.

## Reporting problems and ideas

Please open an issue on
[GitHub](https://github.com/a-kaplun-mphys/Latex-difference-viewer/issues).
For comparison problems, attach two small `.tex` files that show the
behaviour and describe what you expected.

## Development setup

```bash
git clone https://github.com/a-kaplun-mphys/Latex-difference-viewer.git
cd Latex-difference-viewer
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
python main.py examples/old.tex examples/new.tex
```

The application needs only the Python standard library (3.10 or newer with
Tkinter).

## Code structure

| File | Content |
|---|---|
| `texdiff/diff_engine.py` | comparison logic without any GUI code: alignment, word-level differences, sections, HTML export |
| `texdiff/latexdiff_runner.py` | running latexdiff, pdflatex and BibTeX |
| `texdiff/app.py` | Tkinter user interface |
| `texdiff/__init__.py` | version and project metadata |
| `tests/` | unit tests for the comparison logic |
| `docs/USER_GUIDE.md` | user manual (also shown in the application) |
| `packaging/version_info.txt` | Windows file properties of the executable |
| `build_exe.cmd` | one-step Windows build with PyInstaller |

Please keep the comparison logic in `diff_engine.py` free of GUI code, so that
it stays easy to test.

## Tests

```bash
python -m unittest discover -s tests -t .
```

Add a test for every bug fix or new comparison feature.

## Releasing

1. Update `__version__` in `texdiff/__init__.py`, the version numbers in
   `packaging/version_info.txt` and `CITATION.cff`, and add an entry to
   `CHANGELOG.md`.
2. Run `build_exe.cmd` on Windows.
3. Create a GitHub release with the tag `vX.Y.Z` and attach
   `dist\TeX Diff Viewer.exe`.

By contributing you agree that your contributions are released under the MIT
License of this project.
