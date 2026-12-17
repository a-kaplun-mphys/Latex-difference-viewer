"""Line- and word-level comparison of two LaTeX sources (no GUI code).

The comparison works in two stages:

1. Lines are aligned with :class:`difflib.SequenceMatcher` (optionally after
   ignoring whitespace and/or LaTeX comments). Each aligned pair becomes a
   :class:`Row`; deleted or inserted lines are padded with empty filler rows so
   that both sides always have the same number of rows and can be scrolled
   together.
2. Inside a modified pair of lines, LaTeX-aware tokens (commands such as
   ``\\section``, words, numbers, single symbols, whitespace) are compared to
   find the exact changed character ranges.

Part of TeX Diff Viewer. Copyright (c) 2026 Aleksandr Kaplun, MIT License.
"""

from dataclasses import dataclass, field
import difflib
import html
import re

# LaTeX-aware tokens: control words (\section, \alpha*), control symbols (\%),
# words/numbers, runs of whitespace, any other single character.
TOKEN_RE = re.compile(r"\\[A-Za-z@]+\*?|\\.|[^\W_]+|\s+|.", re.UNICODE | re.DOTALL)
HEADING_RE = re.compile(
    r"\\(part|chapter|section|subsection|subsubsection|paragraph)\*?\s*(?:\[[^\]]*\])?\s*\{"
)
HEADING_LEVEL = {
    "part": 0, "chapter": 1, "section": 2, "subsection": 3,
    "subsubsection": 4, "paragraph": 5,
}
# Paired lines less similar than this are shown as completely changed,
# without word-level marks (which would only be noise).
WORD_DIFF_MIN_RATIO = 0.3


@dataclass
class Row:
    """One displayed row: a left line, a right line, or both."""

    tag: str  # "equal", "replace", "delete" or "insert"
    left_no: int | None
    left: str | None
    right_no: int | None
    right: str | None
    left_spans: list = field(default_factory=list)  # [(start, end), ...]
    right_spans: list = field(default_factory=list)
    change: int | None = None  # index into DiffResult.changes


@dataclass
class Change:
    """A block of consecutive changed rows."""

    index: int
    tag: str
    left_lines: tuple  # (first, last) 1-based, or None
    right_lines: tuple
    first_row: int
    last_row: int
    section: str

    @property
    def kind(self):
        return {"replace": "modified", "delete": "deleted", "insert": "added"}[self.tag]

    def label(self):
        def lines(span):
            if span is None:
                return "-"
            first, last = span
            return f"{first}" if first == last else f"{first}-{last}"

        where = f"L {lines(self.left_lines)} | R {lines(self.right_lines)}"
        return f"{self.index + 1:>3}. {self.kind:<8} {where}  {self.section}".rstrip()


@dataclass
class DiffResult:
    rows: list
    changes: list
    left_line_count: int
    right_line_count: int

    @property
    def stats(self):
        modified = sum(1 for row in self.rows if row.tag == "replace")
        deleted = sum(1 for row in self.rows if row.tag == "delete")
        added = sum(1 for row in self.rows if row.tag == "insert")
        return {
            "changes": len(self.changes),
            "modified": modified,
            "deleted": deleted,
            "added": added,
        }

    @property
    def identical(self):
        return not self.changes


def strip_comment(line):
    """Remove a LaTeX comment (an unescaped ``%`` and everything after it)."""
    backslashes = 0
    for position, character in enumerate(line):
        if character == "\\":
            backslashes += 1
            continue
        if character == "%" and backslashes % 2 == 0:
            return line[:position].rstrip()
        backslashes = 0
    return line


def normalize(line, ignore_whitespace=False, ignore_comments=False):
    if ignore_comments:
        line = strip_comment(line)
    if ignore_whitespace:
        line = " ".join(line.split())
    return line


def tokenize(text):
    return TOKEN_RE.findall(text)


def _merge(spans):
    merged = []
    for start, end in sorted(spans):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(end, merged[-1][1]))
        else:
            merged.append((start, end))
    return merged


def inline_spans(left, right, ignore_whitespace=False):
    """Character ranges that differ between two lines, for each side.

    Returns ``(left_spans, right_spans, ratio)`` where ``ratio`` is the token
    similarity (1.0 = identical).
    """
    left_tokens, right_tokens = tokenize(left), tokenize(right)

    def key(token):
        if ignore_whitespace and token.isspace():
            return " "
        return token

    matcher = difflib.SequenceMatcher(
        None, [key(t) for t in left_tokens], [key(t) for t in right_tokens], autojunk=False
    )
    left_offsets = [0]
    for token in left_tokens:
        left_offsets.append(left_offsets[-1] + len(token))
    right_offsets = [0]
    for token in right_tokens:
        right_offsets.append(right_offsets[-1] + len(token))

    left_spans, right_spans = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        for offsets, tokens, start, stop, spans in (
            (left_offsets, left_tokens, i1, i2, left_spans),
            (right_offsets, right_tokens, j1, j2, right_spans),
        ):
            if start == stop:
                continue
            if ignore_whitespace and all(t.isspace() for t in tokens[start:stop]):
                continue
            spans.append((offsets[start], offsets[stop]))
    return _merge(left_spans), _merge(right_spans), matcher.ratio()


def find_headings(lines):
    """List of (line_index, level, title) for sectioning commands."""
    headings = []
    for index, line in enumerate(lines):
        code = strip_comment(line)
        match = HEADING_RE.search(code)
        if not match:
            continue
        # Title: balanced braces after the command.
        depth, start, title = 1, match.end(), ""
        for position in range(start, len(code)):
            character = code[position]
            if character == "{":
                depth += 1
            elif character == "}":
                depth -= 1
                if depth == 0:
                    title = code[start:position]
                    break
        else:
            title = code[start:]
        title = re.sub(r"\s+", " ", title).strip()
        headings.append((index, HEADING_LEVEL[match.group(1)], title or match.group(1)))
    return headings


def section_at(headings, line_index):
    """Title of the innermost heading at or before ``line_index``."""
    current = ""
    for index, _level, title in headings:
        if index > line_index:
            break
        current = title
    return current


def compare(left_text, right_text, ignore_whitespace=False, ignore_comments=False):
    """Compare two documents and return a :class:`DiffResult`."""
    left_lines = left_text.splitlines()
    right_lines = right_text.splitlines()
    left_keys = [normalize(l, ignore_whitespace, ignore_comments) for l in left_lines]
    right_keys = [normalize(l, ignore_whitespace, ignore_comments) for l in right_lines]
    matcher = difflib.SequenceMatcher(None, left_keys, right_keys, autojunk=False)
    left_headings = find_headings(left_lines)
    right_headings = find_headings(right_lines)

    rows, changes = [], []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                rows.append(Row("equal", i1 + offset + 1, left_lines[i1 + offset],
                                j1 + offset + 1, right_lines[j1 + offset]))
            continue
        change_index = len(changes)
        first_row = len(rows)
        count = max(i2 - i1, j2 - j1)
        for offset in range(count):
            left_index = i1 + offset if offset < i2 - i1 else None
            right_index = j1 + offset if offset < j2 - j1 else None
            left = left_lines[left_index] if left_index is not None else None
            right = right_lines[right_index] if right_index is not None else None
            if left is not None and right is not None:
                row_tag = "replace"
                left_spans, right_spans, ratio = inline_spans(left, right, ignore_whitespace)
                if ratio < WORD_DIFF_MIN_RATIO:
                    left_spans = [(0, len(left))] if left else []
                    right_spans = [(0, len(right))] if right else []
            elif left is not None:
                row_tag, left_spans, right_spans = "delete", [(0, len(left))], []
            else:
                row_tag, left_spans, right_spans = "insert", [], [(0, len(right))]
            rows.append(Row(
                row_tag,
                left_index + 1 if left_index is not None else None, left,
                right_index + 1 if right_index is not None else None, right,
                left_spans, right_spans, change_index,
            ))
        if j2 > j1:
            section = section_at(right_headings, j1)
        else:
            section = section_at(left_headings, i1)
        changes.append(Change(
            change_index, tag,
            (i1 + 1, i2) if i2 > i1 else None,
            (j1 + 1, j2) if j2 > j1 else None,
            first_row, len(rows) - 1, section,
        ))
    return DiffResult(rows, changes, len(left_lines), len(right_lines))


def read_text(path):
    """Read a text file as UTF-8, falling back to Latin-1."""
    with open(path, "rb") as handle:
        data = handle.read()
    for encoding in ("utf-8-sig", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def _marked(text, spans, css_class):
    if text is None:
        return ""
    parts, position = [], 0
    for start, end in spans:
        parts.append(html.escape(text[position:start]))
        parts.append(f'<span class="{css_class}">{html.escape(text[start:end])}</span>')
        position = end
    parts.append(html.escape(text[position:]))
    return "".join(parts)


def to_html(result, left_name, right_name, context=None):
    """Standalone HTML page with the side-by-side comparison.

    ``context`` = number of unchanged lines to keep around each change
    (``None`` keeps the whole documents).
    """
    keep = set(range(len(result.rows)))
    if context is not None:
        keep = set()
        for change in result.changes:
            keep.update(range(max(0, change.first_row - context),
                              min(len(result.rows), change.last_row + context + 1)))
    stats = result.stats
    out = [
        "<!doctype html><html><head><meta charset='utf-8'>",
        f"<title>{html.escape(left_name)} vs {html.escape(right_name)}</title>",
        """<style>
body{font:14px "Segoe UI",Arial,sans-serif;margin:16px;color:#222}
table{border-collapse:collapse;width:100%;table-layout:fixed}
td{font:12.5px Consolas,"DejaVu Sans Mono",monospace;white-space:pre-wrap;
word-break:break-all;vertical-align:top;padding:1px 6px}
td.no{width:3.5em;text-align:right;color:#888;background:#f6f6f6}
th{text-align:left;padding:6px;background:#eef2f7}
tr.replace td.code{background:#fff4c2}tr.delete td.l{background:#ffe0e0}
tr.insert td.r{background:#e1f5e1}tr.delete td.r,tr.insert td.l{background:#eee}
span.del{background:#ff9f9f}span.ins{background:#87d687}
tr.gap td{background:#dde3ea;color:#555;text-align:center}
tr.head td{border-top:2px solid #6b8fc7}
</style></head><body>""",
        f"<h2>{html.escape(left_name)} &rarr; {html.escape(right_name)}</h2>",
        f"<p>{stats['changes']} changes: {stats['modified']} modified, "
        f"{stats['deleted']} deleted and {stats['added']} added lines.</p>",
        "<table><tr><th colspan=2>" + html.escape(left_name)
        + "</th><th colspan=2>" + html.escape(right_name) + "</th></tr>",
    ]
    previous = -1
    for index, row in enumerate(result.rows):
        if index not in keep:
            continue
        if previous != -1 and index != previous + 1:
            out.append("<tr class='gap'><td colspan=4>&#8942;</td></tr>")
        previous = index
        head = row.change is not None and result.changes[row.change].first_row == index
        css = row.tag + (" head" if head else "")
        out.append(
            f"<tr class='{css}'><td class='no'>{row.left_no or ''}</td>"
            f"<td class='code l'>{_marked(row.left, row.left_spans, 'del')}</td>"
            f"<td class='no'>{row.right_no or ''}</td>"
            f"<td class='code r'>{_marked(row.right, row.right_spans, 'ins')}</td></tr>"
        )
    out.append("</table></body></html>")
    return "\n".join(out)
