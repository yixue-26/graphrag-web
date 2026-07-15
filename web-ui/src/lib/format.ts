import type { SearchMethod } from "../api/types";

// Ported from the Streamlit app's ui/search.py: format_response_hyperlinks.
// Turns citation markers like "Entities (2, 3)" inside the answer into anchor
// links "<a href='#<method>-entities-2'>2</a>" that jump to the matching
// citation table row (whose DOM id is built by CitationTable).
const CITATION_KEY_MAP: Array<[string, string]> = [
  ["Entities", "entities"],
  ["Sources", "sources"],
  ["Documents", "sources"],
  ["Relationships", "relationships"],
  ["Reports", "reports"],
  ["Claims", "claims"],
];

const PAREN_NUMBERS = /\(\d+(?:,\s*\d+)*(?:,\s*\+more)?\)/;

function linkifyByKey(text: string, key: string, anchor: string, method: string): string {
  const re = new RegExp(`${key} ${PAREN_NUMBERS.source}`, "g");
  return text.replace(re, (occurrence) => {
    const inside = occurrence.slice(occurrence.indexOf("(") + 1, occurrence.indexOf(")"));
    const replaced = inside.replace(/(\+more|\d+)/g, (num) => {
      const trimmed = num.trim();
      if (trimmed.toLowerCase() === "+more") return num;
      return `<a href="#${method}-${anchor}-${trimmed}">${num}</a>`;
    });
    return occurrence.replace(inside, replaced);
  });
}

export function formatResponseHyperlinks(response: string, method: string): string {
  let out = response;
  for (const [key, anchor] of CITATION_KEY_MAP) {
    out = linkifyByKey(out, key, anchor, method);
  }
  return out;
}

// DOM id for a citation table row, matching the href targets above.
export function rowAnchorId(method: string, key: string, id: unknown, index: number): string {
  const idStr = typeof id === "string" || typeof id === "number" ? String(id).trim() : `row-${index}`;
  return `${method}-${key}-${idStr}`;
}

const SHORT_WORDS = 12;

export function truncate(text: string, words = SHORT_WORDS): string {
  const arr = text.split(/\s+/);
  return arr.length >= words ? arr.slice(0, words).join(" ") + "…" : text;
}
