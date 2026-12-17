# Example documents

`old.tex` and `new.tex` are two versions of a short made-up note on the damped
harmonic oscillator. They show the typical kinds of edits the viewer
highlights: a typo fix, a changed equation, a renamed section, an added
equation, a removed paragraph, a changed comment and a whitespace-only change.

Open them with

```
python main.py examples/old.tex examples/new.tex
```

or with **File > Open left/right** in the application. Both files compile
with `pdflatex`, so they can also be used to try **latexdiff PDF**.
