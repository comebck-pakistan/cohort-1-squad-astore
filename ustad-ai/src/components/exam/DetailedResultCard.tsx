import { CheckCircle2, XCircle, Home, NotebookPen, RotateCcw, Trophy } from "lucide-react";

import { Link } from "@tanstack/react-router";
import BookmarkButton from "./BookmarkButton";
import ContextualChatButton from "@/components/ai/ContextualChatButton";
import { EXPLAIN_MISTAKE_PROMPT, shouldShowExplainMistake } from "@/lib/contextual-chat";
import { useBookmarkMutation, useSavedQuestionIds } from "@/hooks/use-saved-questions";

interface ResultAnswer {
  question_id: number;
  subject: string;
  topic: string;
  question: string;

  option_a: string;
  option_b: string;
  option_c: string;
  option_d: string;

  selected_option: number;
  correct_option: number;
  is_correct: boolean;

  explanation: string | null;
}

interface DetailedResultCardProps {
  attemptId: number;
  score: number;
  total: number;
  percentage: number;
  subject: string;
  answers: ResultAnswer[];
  onRetake?: () => void;
}

const optionLetters = ["A", "B", "C", "D"];

function getOptionText(answer: ResultAnswer, option: number) {
  const options = [answer.option_a, answer.option_b, answer.option_c, answer.option_d];

  return options[option] ?? "Not answered";
}

export default function DetailedResultCard({
  attemptId,
  score,
  total,
  percentage,
  subject,
  answers,
  onRetake,
}: DetailedResultCardProps) {
  const questionIds = answers.map((answer) => answer.question_id);
  const savedIdsQuery = useSavedQuestionIds(questionIds);
  const bookmarkMutation = useBookmarkMutation();
  const savedIds = new Set(savedIdsQuery.data ?? []);

  return (
    <div className="mx-auto w-full max-w-5xl space-y-8 pt-4 sm:pt-6">
      {/* ================= SUMMARY ================= */}

      <div className="rounded-3xl border border-slate-200 bg-white p-10 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="text-center">
          <div className="mx-auto flex h-20 w-20 items-center justify-center rounded-full bg-blue-100 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
            <Trophy size={36} />
          </div>

          <h1 className="mt-6 text-4xl font-extrabold text-slate-900 dark:text-white">
            Test Complete
          </h1>

          <p className="mt-3 text-slate-500 dark:text-slate-400">
            Here is your detailed performance.
          </p>

          <div className="mt-8 text-7xl font-extrabold text-slate-900 dark:text-white">
            {percentage}%
          </div>

          <p className="mt-3 text-lg text-slate-500 dark:text-slate-400">
            {score} / {total} correct
          </p>
        </div>

        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          <div className="rounded-2xl bg-slate-50 p-5 dark:bg-slate-800">
            <p className="text-sm text-slate-500 dark:text-slate-400">Subject</p>

            <p className="mt-1 text-lg font-bold text-slate-900 dark:text-white">{subject}</p>
          </div>

          <div className="rounded-2xl bg-slate-50 p-5 dark:bg-slate-800">
            <p className="text-sm text-slate-500 dark:text-slate-400">Questions</p>

            <p className="mt-1 text-lg font-bold text-slate-900 dark:text-white">{total}</p>
          </div>
        </div>
      </div>

      {/* ================= QUESTION REVIEW ================= */}

      <div className="space-y-6">
        {answers.map((answer, index) => {
          const selectedText = getOptionText(answer, answer.selected_option);

          const correctText = getOptionText(answer, answer.correct_option);

          const isCorrect = answer.is_correct;

          return (
            <div
              key={answer.question_id}
              className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900"
            >
              {/* Question header */}

              <div className="flex items-start justify-between gap-4">
                <div>
                  <div className="flex flex-wrap items-center gap-3">
                    <span className="rounded-full bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
                      Question {index + 1}
                    </span>

                    <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      {answer.subject}
                    </span>

                    <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                      {answer.topic}
                    </span>
                  </div>

                  <h2 className="mt-6 text-xl font-bold leading-8 text-slate-900 dark:text-white">
                    {answer.question}
                  </h2>
                </div>

                <div className="flex shrink-0 items-center gap-3">
                  {shouldShowExplainMistake(isCorrect) && (
                    <ContextualChatButton
                      label="Explain my mistake"
                      prompt={EXPLAIN_MISTAKE_PROMPT}
                      context={{
                        type: "attempt_question",
                        attempt_id: attemptId,
                        question_id: answer.question_id,
                      }}
                    />
                  )}
                  <Link
                    to="/notes"
                    search={{
                      new: "mcq",
                      questionId: answer.question_id,
                      subject: answer.subject,
                      topic: answer.topic,
                      question: answer.question,
                      correctAnswer: correctText,
                    }}
                    aria-label={`Make a note for question ${index + 1}`}
                    className="inline-flex h-9 items-center gap-2 rounded-xl border border-slate-200 px-3 text-sm font-semibold text-slate-600 transition hover:bg-slate-50 hover:text-blue-600 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-blue-300"
                  >
                    <NotebookPen className="h-4 w-4" aria-hidden="true" />
                    <span className="hidden sm:inline">Make Note</span>
                  </Link>
                  <BookmarkButton
                    isSaved={savedIds.has(answer.question_id)}
                    isLoading={
                      bookmarkMutation.isPending &&
                      bookmarkMutation.variables?.questionId === answer.question_id
                    }
                    disabled={!savedIdsQuery.isSuccess || bookmarkMutation.isPending}
                    onToggle={() =>
                      bookmarkMutation.mutate({
                        questionId: answer.question_id,
                        shouldSave: !savedIds.has(answer.question_id),
                      })
                    }
                  />
                  {isCorrect ? (
                    <CheckCircle2 className="shrink-0 text-green-600" size={28} />
                  ) : (
                    <XCircle className="shrink-0 text-red-600" size={28} />
                  )}
                </div>
              </div>

              {/* Your answer */}

              <div className="mt-8">
                <p className="text-sm font-semibold text-slate-500 dark:text-slate-400">
                  Your answer
                </p>

                <div
                  className={`mt-2 rounded-2xl border p-4 ${
                    isCorrect
                      ? "border-green-200 bg-green-50 dark:border-green-500/20 dark:bg-green-500/10"
                      : "border-red-200 bg-red-50 dark:border-red-500/20 dark:bg-red-500/10"
                  }`}
                >
                  <span className="font-bold">{optionLetters[answer.selected_option] ?? "?"}.</span>{" "}
                  {selectedText}
                </div>
              </div>

              {/* Correct answer */}

              {!isCorrect && (
                <div className="mt-5">
                  <p className="text-sm font-semibold text-slate-500 dark:text-slate-400">
                    Correct answer
                  </p>

                  <div className="mt-2 rounded-2xl border border-green-200 bg-green-50 p-4 dark:border-green-500/20 dark:bg-green-500/10">
                    <span className="font-bold text-green-700 dark:text-green-300">
                      {optionLetters[answer.correct_option] ?? "?"}.
                    </span>{" "}
                    {correctText}
                  </div>
                </div>
              )}

              {/* Explanation */}

              {answer.explanation && (
                <div className="mt-6 rounded-2xl bg-blue-50 p-5 dark:bg-blue-500/10">
                  <p className="text-sm font-bold text-blue-900 dark:text-blue-200">Explanation</p>

                  <p className="mt-2 leading-7 text-blue-900/80 dark:text-blue-100/80">
                    {answer.explanation}
                  </p>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* ================= ACTIONS ================= */}

      <div className="flex flex-col gap-4 pb-12 sm:flex-row">
        <button
          type="button"
          onClick={onRetake}
          className="flex flex-1 items-center justify-center gap-2 rounded-2xl bg-blue-600 px-6 py-4 font-semibold text-white transition hover:bg-blue-700"
        >
          <RotateCcw size={18} />
          Retake Test
        </button>

        <Link
          to="/dashboard"
          className="flex flex-1 items-center justify-center gap-2 rounded-2xl border border-slate-300 px-6 py-4 font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
        >
          <Home size={18} />
          Back to Dashboard
        </Link>
      </div>
    </div>
  );
}
