#!/usr/bin/env python3
"""Strip markdown and code from a Claude reply so it reads naturally aloud.

Reads text on stdin, writes cleaned text on stdout, one sentence per line, so
each sentence can be synthesized on its own. Fenced code blocks and tables are
removed entirely (they are unlistenable); inline code keeps its contents. Bare
URLs are read as "link" and file paths as their last part.
"""
import re
import sys

URL = re.compile(r"<?\bhttps?://[^\s<>]*[^\s<>.,;:!?'\")\]]>?")
PATH = re.compile(r"(?<![\w./~-])(?:~|\.{1,2})?/?(?:[\w.@+-]+/)+[\w.@+-]*")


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


def clean(text):
    # Remove fenced code blocks and table rows entirely.
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"~~~.*?~~~", " ", text, flags=re.DOTALL)
    text = re.sub(r"^[ \t]*\|.*\|[ \t]*$", " ", text, flags=re.MULTILINE)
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
    return "\n".join(re.split(r"(?<=[.!?])\s+", text))


def main():
    sys.stdout.write(clean(sys.stdin.read()))


if __name__ == "__main__":
    main()
