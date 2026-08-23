import assert from "node:assert/strict";

import {
  canSaveContextualAssistant,
  contextualNoteTitle,
  EXPLAIN_MISTAKE_PROMPT,
  SAVED_QUESTION_PROMPT,
  shouldShowExplainMistake,
} from "./contextual-chat.ts";

const context = {
  type: "attempt_question" as const,
  attempt_id: 12,
  question_id: 44,
  subject: "Physics",
  topic: "Current Electricity",
  available: true,
};

assert.equal(shouldShowExplainMistake(false), true);
assert.equal(shouldShowExplainMistake(true), false);
assert.match(EXPLAIN_MISTAKE_PROMPT, /underlying concept/);
assert.match(SAVED_QUESTION_PROMPT, /understand this question/);
assert.equal(canSaveContextualAssistant("assistant", context), true);
assert.equal(canSaveContextualAssistant("user", context), false);
assert.equal(canSaveContextualAssistant("assistant", null), false);
assert.equal(contextualNoteTitle(context), "Current Electricity — Ustad explanation");
assert.equal(contextualNoteTitle({ ...context, topic: null }), "Physics — Ustad explanation");

console.log("contextual chat tests passed");
