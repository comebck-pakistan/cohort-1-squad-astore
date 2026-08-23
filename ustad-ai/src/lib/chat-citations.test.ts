import assert from "node:assert/strict";

import type { PersistentChatMessage } from "./api.ts";
import { citationDetails, citationPublication, messageCitations } from "./chat-citations.ts";

const message = {
  id: "message",
  chat_id: "chat",
  request_id: "request",
  role: "assistant",
  content: "Grounded answer [Source 1]",
  created_at: "2026-08-23T00:00:00Z",
  metadata: {
    citations: [
      {
        source_number: 1,
        document_id: "document",
        chunk_id: "chunk",
        title: "PMDC MDCAT Uniform Curriculum 2025",
        source_type: "syllabus",
        publisher: null,
        edition: "2025",
        source_reference: "PMDC curriculum",
        subject: "Biology",
        topic: null,
        chapter: null,
        section: "Bioenergetics",
        page_start: 4,
        page_end: 6,
      },
      { title: "malformed" },
    ],
  },
} satisfies PersistentChatMessage;

const citations = messageCitations(message);
assert.equal(citations.length, 1);
assert.deepEqual(citationDetails(citations[0]), ["Biology", "Section: Bioenergetics", "pp. 4–6"]);
assert.equal(citationPublication(citations[0]), "2025 · PMDC curriculum");
assert.deepEqual(messageCitations({ ...message, metadata: {} }), []);
assert.deepEqual(messageCitations({ ...message, metadata: { citations: "old" } }), []);

console.log("chat citation tests passed");
