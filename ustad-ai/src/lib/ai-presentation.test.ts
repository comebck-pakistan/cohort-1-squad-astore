import assert from "node:assert/strict";

import { AI_UNAVAILABLE_MESSAGE, PERFORMANCE_LABELS } from "./ai-presentation.ts";

assert.equal(PERFORMANCE_LABELS.averageTestScore, "Average Test Score");
assert.equal(PERFORMANCE_LABELS.overallQuestionAccuracy, "Overall Question Accuracy");
assert.notEqual(PERFORMANCE_LABELS.averageTestScore, PERFORMANCE_LABELS.overallQuestionAccuracy);
assert.equal(
  AI_UNAVAILABLE_MESSAGE,
  "The AI Tutor is temporarily unavailable. Your quizzes, notes, and study tools are still available.",
);

console.log("AI presentation contract tests passed");
