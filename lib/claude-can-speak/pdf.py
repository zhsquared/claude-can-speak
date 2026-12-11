#!/usr/bin/env python3
"""Turn a PDF's text into sentences that read naturally aloud.

Usage: pdf.py <file.pdf> <pages file>

Writes the sections on stdout in clean.py's form: one sentence per line, a
blank line between sections. A section is a paragraph, and a heading belongs
to the text under it. The pages file gets one line per page of the PDF: the
number of the first sentence on that page, counted from 0. A sentence that
runs over a page break counts for the page it ends on.

The text comes from pdftotext. Wrapped lines are joined into paragraphs; page
numbers, headers, footers, notices repeated on most pages, and runs of stray
short lines (figure labels, table cells) are dropped. A PDF with almost no
text, or whose text is not in lines of prose (a scan, handwriting), is
refused: exit status 2 and the reason on stderr.
"""
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from statistics import median

from clean import URL

PAGE_NUMBER = re.compile(r"(?i)^\s*(?:page\s+)?\d+(?:\s*(?:of|/)\s*\d+)?\s*$")
ENDS_SENTENCE = re.compile(r"[.!?][\"')\]]*$")
# Where a sentence may end: its last mark, any closing quote or bracket, a gap.
BOUNDARY = re.compile(r"[.!?][\"')\]]*(\s+)")
ABBREVIATIONS = frozenset(
    "al app approx ca cf ch def dr eq eqn eqs fig figs inc jr mr mrs ms p pp "
    "prof ref refs resp sec secs sr st tab thm vol vs".split())
LETTERS_AND_DOTS = re.compile(r"(?:[A-Za-z]\.)+[A-Za-z]")
# An equation made with LaTeXiT carries its source as one long base64 word.
LATEXIT = re.compile(r"<latexit.*?</latexit>|<latexit[^\n]*", re.DOTALL)
BLOB = re.compile(r"\S{60,}")
# A heading in small capitals comes out as "I NTRODUCTION".
SMALL_CAPS = re.compile(r"\b([A-Z]) ([A-Z]{2,})\b")


def refuse(reason):
    print(f"pdf.py: {reason}", file=sys.stderr)
    sys.exit(2)


def extract(path):
    """The PDF's pages as text, in reading order."""
    try:
        run = subprocess.run(["pdftotext", "-enc", "UTF-8", path, "-"], capture_output=True)
    except FileNotFoundError:
        refuse("pdftotext is not installed (package poppler-utils)")
    if run.returncode != 0:
        error = run.stderr.decode("utf-8", "replace").strip().splitlines()
        refuse(f"pdftotext could not read it: {error[0] if error else 'no reason given'}")
    # NFKC turns ligatures such as "ﬁ" and superscript digits into plain ones.
    text = unicodedata.normalize("NFKC", run.stdout.decode("utf-8", "replace"))
    pages = BLOB.sub(" ", LATEXIT.sub(" ", text)).split("\f")
    # pdftotext ends every page, also the last, with a form feed.
    if pages and not pages[-1].strip():
        pages.pop()
    return pages


def check_readable(pages):
    """Refuses a scan: almost no text, or text in fragments, not lines of prose."""
    lines = [line.split() for page in pages for line in page.splitlines() if line.strip()]
    words = sum(len(line) for line in lines)
    if words < 20 * len(pages):
        refuse("it has almost no text; a scanned PDF needs OCR first")
    if sum(len(line) for line in lines if len(line) >= 5) < 0.2 * words:
        refuse("its text is not in lines of prose (handwriting or a scan); it needs OCR first")


def body_width(pages):
    """The usual length of a line of prose, which a paragraph's last line falls short of."""
    lengths = [len(line.strip()) for page in pages for line in page.splitlines()
               if len(line.split()) >= 5]
    return median(lengths) if lengths else 0


def masked(line):
    """A line with its digits masked, so a header matches across page numbers."""
    return re.sub(r"\d+", "#", " ".join(line.split()))


def repeated_lines(pages):
    """Headers and footers (lines among the first or last two of 3 or more
    pages) and notices (lines anywhere on nearly a third of the pages)."""
    at_edge, anywhere = Counter(), Counter()
    for page in pages:
        lines = [masked(line) for line in page.splitlines() if line.strip()]
        at_edge.update(set(lines[:2] + lines[-2:]))
        anywhere.update(set(lines))
    often = max(5, 0.3 * len(pages))
    return ({key for key, n in at_edge.items() if n >= 3},
            {key for key, n in anywhere.items() if n >= often})


def join(text, line):
    """Adds a wrapped line; a word split at a hyphen is joined without a space."""
    if not text:
        return line
    return text + line if text.endswith("-") and text[-2:-1].isalpha() else f"{text} {line}"


def page_paragraphs(page, headers, notices, width):
    """A page's paragraphs. A blank line ends one, and so does a short line
    before a line that starts anew: a paragraph's last line, or a heading."""
    lines = page.splitlines()
    filled = [i for i, line in enumerate(lines) if line.strip()]
    edges = set(filled[:2] + filled[-2:])
    out, text = [], ""
    for i, line in enumerate(lines):
        line = line.strip()
        key = masked(line)
        if PAGE_NUMBER.match(line) or key in notices or (i in edges and key in headers):
            continue
        if not line:
            if text:
                out.append(text)
                text = ""
            continue
        text = join(text, line)
        after = lines[i + 1].strip() if i + 1 < len(lines) else ""
        starts_anew = after[:1].isupper() or after[:1].isdigit() or after[:1] in ("•", "(")
        if len(line) < 0.6 * width and starts_anew and not line.endswith((",", ";", ":", "-")):
            out.append(text)
            text = ""
    if text:
        out.append(text)
    return out


def drop_stray_runs(paragraphs):
    """Drops runs of 3 or more paragraphs of at most 3 words: figure labels, table cells."""
    out, run = [], []
    for item in paragraphs:
        if len(item[1].split()) <= 3:
            run.append(item)
            continue
        if len(run) < 3:
            out += run
        run = []
        out.append(item)
    if len(run) < 3:
        out += run
    return out


def sentences(text):
    """Splits a paragraph into sentences, not after an abbreviation or an initial."""
    text = " ".join(URL.sub("link", text).split())
    out, start = [], 0
    for m in BOUNDARY.finditer(text):
        words = text[start:m.start()].split()
        word = words[-1].lstrip("([\"'") if words else ""
        shortened = text[m.start()] == "." and (
            word.lower() in ABBREVIATIONS or re.fullmatch(r"[A-Z]", word)
            or LETTERS_AND_DOTS.fullmatch(word))
        if shortened or text[m.end():m.end() + 1].islower():
            continue
        out.append(text[start:m.start(1)])
        start = m.end()
    if text[start:]:
        out.append(text[start:])
    # What is left of an equation can be marks alone, with nothing to say.
    return [s for s in out if any(c.isalnum() for c in s)]


def paragraphs_of(pages):
    """The PDF's paragraphs as (page, text, breaks); pages count from 1. A
    paragraph cut by a page break is one paragraph, and breaks lists each
    later page it reaches with the number of its sentence that crosses over."""
    headers, notices = repeated_lines(pages)
    width = body_width(pages)
    out = []
    for number, page in enumerate(pages, 1):
        for text in page_paragraphs(page, headers, notices, width):
            last = out[-1] if out else None
            reached = (last[2][-1][0] if last[2] else last[0]) if last else number
            # A paragraph cut by a page break goes on in lower case.
            if reached < number and not ENDS_SENTENCE.search(last[1]) and text[:1].islower():
                crossing = max(len(sentences(last[1])) - 1, 0)
                # pdftotext rejoins a hyphenated word within a page, not across two.
                split_word = last[1].endswith("-") and last[1][-2:-1].isalpha()
                whole = last[1][:-1] + text if split_word else join(last[1], text)
                out[-1] = (last[0], whole, last[2] + [(number, crossing)])
            else:
                out.append((number, text, []))
    return drop_stray_runs(out)


def sections_of(pages):
    """The PDF's sections, each a list of (page, sentence)."""
    sections, heading = [], []
    for start, text, breaks in paragraphs_of(pages):
        unfinished = not ENDS_SENTENCE.search(text)
        # A short unfinished paragraph is a heading: it opens the next section.
        is_heading = unfinished and len(text.split()) <= 12
        if is_heading:
            text = SMALL_CAPS.sub(r"\1\2", text)
        parts = sentences(text)
        if not parts:
            continue
        # Ending it as a sentence makes the voice pause after it.
        if unfinished and (text[-1].isalnum() or text[-1] in ")]\"'"):
            parts[-1] += "."
        on_page = [start] * len(parts)
        for page, crossing in breaks:
            crossing = min(crossing, len(parts) - 1)
            on_page[crossing:] = [page] * (len(parts) - crossing)
        found = list(zip(on_page, parts))
        if is_heading:
            heading += found
        else:
            sections.append(heading + found)
            heading = []
    if heading:
        sections.append(heading)
    return sections


def page_starts(sections, count):
    """For each page, its first sentence, else the next page's."""
    starts, n = {}, 0
    for section in sections:
        for page, _ in section:
            starts.setdefault(page, n)
            n += 1
    out, following = [], max(n - 1, 0)
    for page in range(count, 0, -1):
        following = starts.get(page, following)
        out.append(following)
    return out[::-1]


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: pdf.py <file.pdf> <pages file>")
    pages = extract(sys.argv[1])
    check_readable(pages)
    sections = sections_of(pages)
    if not sections:
        refuse("nothing to read was left after dropping headers and stray lines")
    with open(sys.argv[2], "w") as f:
        f.write("".join(f"{start}\n" for start in page_starts(sections, len(pages))))
    sys.stdout.write("\n\n".join("\n".join(s for _, s in section) for section in sections))


if __name__ == "__main__":
    main()
