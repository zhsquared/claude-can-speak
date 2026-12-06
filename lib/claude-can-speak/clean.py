#!/usr/bin/env python3
"""Strip markdown and code from a Claude reply so it reads naturally aloud.

Reads text on stdin and writes its sections on stdout: one sentence per line,
a blank line between sections. A section is a paragraph or a list, and a
heading belongs to the text under it. Fenced code blocks and tables are removed
entirely (they are unlistenable); inline code keeps its contents. Bare URLs are
read as "link" and file paths as their last part.
"""
import re
import sys

URL = re.compile(r"<?\bhttps?://[^\s<>]*[^\s<>.,;:!?'\")\]]>?")
PATH = re.compile(r"(?<![\w./~-])(?:~|\.{1,2})?/?(?:[\w.@+-]+/)+[\w.@+-]*")
HEADING = re.compile(r"^[ \t]*#{1,6}[ \t]")
LIST_ITEM = re.compile(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]")


def last_part(m):
    """Shorten a file path to its last part, leaving "and/or", "1/2" as is."""
    whole = m.group(0)
    path = whole.rstrip(".")
    parts = [p for p in path.split("/") if p not in ("", "~", ".", "..")]
    is_path = parts and re.search(r"[A-Za-z]", path) and (
        path.startswith(("/", "~/", "./", "../"))
        or path.count("/") >= 2
        or path.endswith("/")
        or re.search(r"\.[A-Za-z]\w*$", parts[-1]))
    return parts[-1] + whole[len(path):] if is_path else whole


def end_sentence(m):
    """End a heading or list item with a period so it is read as a sentence."""
    line = m.group(1).rstrip()
    core = line.rstrip("*_ ")
    return line + "." if core and core[-1] not in ".!?:;," else line


def clean_block(text):
    """Strip markdown from one block and return its sentences."""
    # Inline code: keep contents, drop backticks.
    text = re.sub(r"`([^`]*)`", r"\1", text)
    # Images / links: keep visible text, drop URL.
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # URLs go before paths, since a URL also has slashes.
    text = URL.sub("link", text)
    text = PATH.sub(last_part, text)
    # Headings and list items end as sentences; heading and bullet markers go,
    # list numbers stay. Then blockquote markers.
    text = re.sub(r"^[ \t]*#{1,6}[ \t]*(.*)$", end_sentence, text, flags=re.MULTILINE)
    text = re.sub(r"^[ \t]*[-*+][ \t]+(.*)$", end_sentence, text, flags=re.MULTILINE)
    text = re.sub(r"^([ \t]*\d+[.)][ \t]+.*)$", end_sentence, text, flags=re.MULTILINE)
    text = re.sub(r"^[ \t]*>[ \t]?", "", text, flags=re.MULTILINE)
    # Emphasis markers around a run of text; "_" only at word edges, so
    # snake_case names keep their underscores.
    text = re.sub(r"\*{1,3}([^*]+)\*{1,3}", r"\1", text)
    text = re.sub(r"(?<!\w)_{1,3}([^_]+)_{1,3}(?!\w)", r"\1", text)
    # Collapse whitespace.
    text = re.sub(r"\s+", " ", text).strip()
    return re.split(r"(?<=[.!?])\s+", text) if text else []


def clean(text):
    """Return the reply's sections, each a list of sentences."""
    # Code blocks and tables go first: a code block may hold blank lines, and
    # both leave a blank line, so the text around them splits into sections.
    text = re.sub(r"```.*?```", "\n\n", text, flags=re.DOTALL)
    text = re.sub(r"~~~.*?~~~", "\n\n", text, flags=re.DOTALL)
    text = re.sub(r"^[ \t]*\|.*\|[ \t]*$", "", text, flags=re.MULTILINE)
    sections = []
    after_heading = after_list = False
    for block in re.split(r"\n[ \t]*\n", text):
        sentences = clean_block(block)
        if not sentences:
            continue
        lines = block.strip().splitlines()
        # A list with blank lines between its items arrives as several blocks.
        if sections and (after_heading or (after_list and LIST_ITEM.match(lines[0]))):
            sections[-1] += sentences
        else:
            sections.append(sentences)
        after_heading = all(HEADING.match(line) for line in lines)
        after_list = any(LIST_ITEM.match(line) for line in lines)
    return sections


def main():
    sections = clean(sys.stdin.read())
    sys.stdout.write("\n\n".join("\n".join(s) for s in sections))


if __name__ == "__main__":
    main()
