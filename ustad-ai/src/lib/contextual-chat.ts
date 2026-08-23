import type { PersistentChatContext } from "./api";

export const EXPLAIN_MISTAKE_PROMPT =
  "Explain why my answer was wrong and help me understand the underlying concept.";
export const SAVED_QUESTION_PROMPT = "Help me understand this question and the concept it tests.";

export function shouldShowExplainMistake(isCorrect: boolean) {
  return !isCorrect;
}

export function canSaveContextualAssistant(
  role: "user" | "assistant",
  context: PersistentChatContext | null | undefined,
) {
  return role === "assistant" && Boolean(context?.available);
}

export function contextualNoteTitle(context: PersistentChatContext | null | undefined) {
  return `${context?.topic || context?.subject || "MCQ"} — Ustad explanation`;
}
