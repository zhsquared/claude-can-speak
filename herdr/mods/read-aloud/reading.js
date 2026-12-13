// The Reading pane's text. claude-can-speak keeps a reply (or file) as it reads it: one sentence a
// line, a blank line between sections. Each section becomes Markdown, with each sentence's place in it.

// Characters Markdown would take as formatting; escaped, so the text shows as it's spoken.
const SPECIAL = /[\\`*_[\]<>#|~]/g;

/** The sections, each with its Markdown and its sentences' [start, end) offsets and numbers. */
export function layout(text) {
  const sections = [];
  let count = 0, current = null;
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) {
      current = null;
      continue;
    }
    if (!current) {
      current = { md: "", spans: [] };
      sections.push(current);
    }
    let escaped = line.replace(SPECIAL, "\\$&");
    // A section starting like a list item stays a paragraph.
    if (!current.md) escaped = escaped.replace(/^(\d+)\./, "$1\\.").replace(/^([-+])/, "\\$1");
    if (current.md) current.md += " ";
    const start = current.md.length;
    current.md += escaped;
    current.spans.push({ sentence: count++, start, end: current.md.length });
  }
  return { sections, count };
}

// A word's start as a share of its sentence: speech takes about the same time per character.
function words(md, span) {
  const length = span.end - span.start;
  return [...md.slice(span.start, span.end).matchAll(/\S+/g)]
    .map(w => ({ at: w.index / length, start: span.start + w.index, end: span.start + w.index + w[0].length }));
}

/** The word being spoken, as [start, end) offsets, once `played` (0 to 1) of the sentence's audio has played. */
export function wordAt(md, span, played) {
  let pick = null;
  for (const w of words(md, span)) {
    if (w.at > played) break;
    pick = w;
  }
  return pick && [pick.start, pick.end];
}

/** When the next word starts, in seconds into the sentence, or null after its last. */
export function nextWordAt(md, span, played, seconds) {
  const next = words(md, span).find(w => w.at > played);
  return next ? next.at * seconds : null;
}
