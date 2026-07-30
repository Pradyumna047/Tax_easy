import type { Citation } from "../api/client";

export function CitationPill({ citation }: { citation: Citation }) {
  return (
    <a className="citation-pill" href={citation.source_url} target="_blank" rel="noreferrer">
      {citation.label}
    </a>
  );
}
