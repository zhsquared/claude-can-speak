// The Reading pane's text. claude-can-speak keeps a reply (or file) as it reads it: one sentence a
// line, a blank line between sections. The pane shows each sentence on a line of its own.

// Characters Markdown would take as formatting; escaped, so the text shows as it's spoken.
const SPECIAL = /[\\`*_[\]<>#|~]/g;

/** A sentence as Markdown that shows as it's spoken, a start like a list item's kept as text. */
export function escape(line) {
  return line.replace(SPECIAL, "\\$&").replace(/^(\d+)\./, "$1\\.").replace(/^([-+])/, "\\$1");
}

/** The sections, each a list of its sentences: { sentence (counted from 0 across the text), md }. */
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
      current = [];
      sections.push(current);
    }
    current.push({ sentence: count++, md: escape(line) });
  }
  return { sections, count };
}

// A word's start as a share of its sentence: speech takes about the same time per character.
function words(md) {
  return [...md.matchAll(/\S+/g)].map(w => ({ at: w.index / md.length, start: w.index, end: w.index + w[0].length }));
}

/** The word being spoken, as [start, end) offsets, once `played` (0 to 1) of the sentence's audio has played. */
export function wordAt(md, played) {
  let pick = null;
  for (const w of words(md)) {
    if (w.at > played) break;
    pick = w;
  }
  return pick && [pick.start, pick.end];
}

/** When the next word starts, in seconds into the sentence, or null after its last. */
export function nextWordAt(md, played, seconds) {
  const next = words(md).find(w => w.at > played);
  return next ? next.at * seconds : null;
}
