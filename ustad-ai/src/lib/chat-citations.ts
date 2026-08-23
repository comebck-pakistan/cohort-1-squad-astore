import type { ChatCitation, PersistentChatMessage } from "./api";

function optionalString(value: unknown): string | null {
  return typeof value === "string" && value.trim() ? value : null;
}

function parseCitation(value: unknown): ChatCitation | null {
  if (!value || typeof value !== "object" || Array.isArray(value)) return null;
  const item = value as Record<string, unknown>;
  if (
    typeof item.source_number !== "number" ||
    typeof item.document_id !== "string" ||
    typeof item.chunk_id !== "string" ||
    typeof item.title !== "string" ||
    typeof item.source_type !== "string" ||
    typeof item.source_reference !== "string"
  ) {
    return null;
  }
  const optionalNumber = (candidate: unknown) => (typeof candidate === "number" ? candidate : null);
  return {
    source_number: item.source_number,
    document_id: item.document_id,
    chunk_id: item.chunk_id,
    title: item.title,
    source_type: item.source_type,
    publisher: optionalString(item.publisher),
    edition: optionalString(item.edition),
    source_reference: item.source_reference,
    subject: optionalString(item.subject),
    topic: optionalString(item.topic),
    chapter: optionalString(item.chapter),
    section: optionalString(item.section),
    page_start: optionalNumber(item.page_start),
    page_end: optionalNumber(item.page_end),
  };
}

export function messageCitations(message: PersistentChatMessage): ChatCitation[] {
  const raw = message.metadata?.citations;
  if (!Array.isArray(raw)) return [];
  return raw.map(parseCitation).filter((item): item is ChatCitation => item !== null);
}

export function citationDetails(citation: ChatCitation): string[] {
  const details: string[] = [];
  if (citation.subject) details.push(citation.subject);
  if (citation.topic && citation.topic !== citation.subject) details.push(citation.topic);
  if (citation.section) details.push(`Section: ${citation.section}`);
  else if (citation.chapter) details.push(`Chapter: ${citation.chapter}`);
  if (citation.page_start !== null) {
    details.push(
      citation.page_end !== null && citation.page_end !== citation.page_start
        ? `pp. ${citation.page_start}–${citation.page_end}`
        : `p. ${citation.page_start}`,
    );
  }
  return details;
}

export function citationPublication(citation: ChatCitation): string | null {
  const publication = [
    citation.publisher,
    citation.edition,
    citation.source_reference !== citation.title ? citation.source_reference : null,
  ]
    .filter(Boolean)
    .join(" · ");
  return publication || null;
}
