# Credits

## Author

**TeX Diff Viewer** is written and maintained by
[Aleksandr Kaplun](https://a-kaplun-mphys.github.io/).

Copyright (c) 2026 Aleksandr Kaplun. Released under the MIT License (see
`LICENSE`).

## Acknowledgements

- [latexdiff](https://github.com/ftilmann/latexdiff) by Frederik Tilmann,
  the standard tool for marking up changes in LaTeX documents, which this
  application can call to produce marked-up PDFs.
- The Python Software Foundation and the developers of Python, Tkinter and
  `difflib`, on which the comparison and the user interface are built.
- The PyInstaller developers, whose tool packages the Windows executable.
- Parts of the code and documentation were developed with the assistance of
  Claude, an AI assistant by Anthropic.

## Third-party software

TeX Diff Viewer uses only the Python standard library. The Windows
executable bundles the Python interpreter and Tcl/Tk; latexdiff and the TeX
programs are **not** included and are only run as separate programs when the
user has installed them.

| Component | Use | Licence |
|---|---|---|
| [Python](https://www.python.org/) and its standard library (`difflib`, `tkinter`, ...) | runtime; bundled in the executable | [Python Software Foundation License 2.0](https://docs.python.org/3/license.html) |
| [Tcl/Tk](https://www.tcl-lang.org/) | user interface toolkit used by Tkinter; bundled in the executable | [Tcl/Tk License](https://www.tcl-lang.org/software/tcltk/license.html) (BSD-style) |
| [PyInstaller](https://pyinstaller.org/) | builds the executable (build tool only) | [GPL 2.0 or later with a bootloader exception](https://pyinstaller.org/en/stable/license.html), which permits distributing the built executable under any licence |
| [latexdiff](https://ctan.org/pkg/latexdiff), F. J. Tilmann | optional; run as an external program for the PDF output; not included | GNU General Public License, version 3 |
| pdflatex, BibTeX (MiKTeX or TeX Live) | optional; run as external programs for the PDF output; not included | licences of the respective TeX distribution |

Shields.io badges in the README are served by [shields.io](https://shields.io/).
