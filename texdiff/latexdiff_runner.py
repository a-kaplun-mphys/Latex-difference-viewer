"""Run latexdiff (and pdflatex/bibtex) to produce a marked-up PDF.

Part of TeX Diff Viewer. Copyright (c) 2026 Aleksandr Kaplun, MIT License.
latexdiff itself (F. J. Tilmann, GPL-3.0) is not included; it is run as a
separate program when it is installed.
"""

from pathlib import Path
import shutil
import subprocess
import sys

MATH_MARKUP = ("whole", "coarse", "fine", "off")

PERL_MISSING = (
    "latexdiff is installed, but Perl is not. latexdiff is a Perl script, and "
    "MiKTeX does not include Perl.\n\n"
    "To fix this:\n"
    "1. Install Strawberry Perl from https://strawberryperl.com/ "
    "(the 64-bit .msi installer, default options).\n"
    "2. Close and reopen TeX Diff Viewer, so that it sees the new PATH.\n"
    "3. If MiKTeX still cannot find Perl, open the MiKTeX Console and choose "
    "Tasks > Refresh file name database, or sign out of Windows and back in."
)


def find_tool(name):
    return shutil.which(name)


def _run(command, cwd, log):
    log(f"$ {' '.join(command)}\n")
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    process = subprocess.run(
        command, cwd=cwd, capture_output=True, text=True,
        encoding="utf-8", errors="replace", creationflags=creationflags,
    )
    if process.stdout:
        log(process.stdout[-4000:])
    if process.stderr:
        log(process.stderr[-4000:])
    return process


def run_latexdiff(old_path, new_path, math_markup="whole", compile_pdf=True, log=print):
    """Create ``<new>_diff.tex`` next to the new file and optionally compile it.

    The file is written next to the new document so that figures, the
    bibliography and included files are found. Returns the path of the PDF
    (or of the .tex file when not compiling). Raises RuntimeError on failure.
    """
    old_path, new_path = Path(old_path).resolve(), Path(new_path).resolve()
    latexdiff = find_tool("latexdiff")
    if latexdiff is None:
        raise RuntimeError(
            "latexdiff was not found. Install it with MiKTeX (package 'latexdiff', "
            "which also needs Perl, e.g. Strawberry Perl) or TeX Live, and make sure "
            "it is on PATH."
        )
    folder = new_path.parent
    diff_tex = folder / f"{new_path.stem}_diff.tex"
    command = [latexdiff, f"--math-markup={math_markup}", "--flatten",
               str(old_path), str(new_path)]
    log(f"$ {' '.join(command)} > {diff_tex.name}\n")
    creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    process = subprocess.run(
        command, cwd=folder, capture_output=True, creationflags=creationflags,
    )
    if process.returncode != 0 or not process.stdout:
        error = process.stderr.decode("utf-8", errors="replace")[-4000:]
        if "script engine 'perl'" in error or "perl: not found" in error.lower():
            raise RuntimeError(PERL_MISSING + "\n\nOriginal message:\n" + error)
        raise RuntimeError("latexdiff failed:\n" + error)
    diff_tex.write_bytes(process.stdout)
    log(f"Wrote {diff_tex}\n")
    if not compile_pdf:
        return diff_tex

    pdflatex = find_tool("pdflatex")
    if pdflatex is None:
        raise RuntimeError("pdflatex was not found on PATH; the .tex file was written.")
    latex_command = [pdflatex, "-interaction=nonstopmode", diff_tex.name]
    _run(latex_command, folder, log)
    bibtex = find_tool("bibtex")
    aux = diff_tex.with_suffix(".aux")
    if bibtex and aux.exists() and "\\bibdata" in aux.read_text(errors="replace"):
        _run([bibtex, diff_tex.stem], folder, log)
    for _ in range(2):
        _run(latex_command, folder, log)
    pdf = diff_tex.with_suffix(".pdf")
    if not pdf.exists():
        raise RuntimeError(
            f"pdflatex did not produce {pdf.name}; see the log above "
            f"and {diff_tex.with_suffix('.log').name}."
        )
    return pdf
