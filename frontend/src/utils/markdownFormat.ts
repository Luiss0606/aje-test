// Utilities to convert plain text from the model into lightweight Markdown
// We preserve content verbatim; only add structure hints (headings/lists)

export function toMarkdown(raw: string): string {
  if (!raw) return raw;

  // If already contains markdown code fences, don't touch
  if (raw.includes("```")) return raw;

  const text = raw.replace(/\r\n?/g, "\n").trim();
  const blocks = text.split(/\n\n+/); // paragraphs/blocks

  const out: string[] = [];

  for (const block of blocks) {
    const lines = block.split(/\n/).map((l) => l.trim());
    if (lines.length === 1) {
      // Single line: if it ends with ':' treat as heading
      const line = lines[0];
      if (/.*:$/u.test(line)) {
        out.push(`### ${line.replace(/:$/u, "").trim()}`);
      } else {
        out.push(line);
      }
      continue;
    }

    // Multi-line blocks: decide if list
    const hasListMarker = lines.some((l) => /^[-*]\s+/.test(l));
    const looksLikeList = !hasListMarker && lines.filter((l) => l.length > 0).length >= 2;

    if (looksLikeList) {
      for (const l of lines) {
        if (!l) { out.push(""); continue; }
        // Treat heading-like lines (ending with ':') as sub-headings
        if (/.*:$/u.test(l)) {
          out.push(`#### ${l.replace(/:$/u, "").trim()}`);
        } else {
          out.push(`- ${l}`);
        }
      }
    } else {
      // Keep as is, but force hard line breaks so Markdown respects newlines
      out.push(lines.join("  \n"));
    }
  }

  return out.join("\n\n");
}
