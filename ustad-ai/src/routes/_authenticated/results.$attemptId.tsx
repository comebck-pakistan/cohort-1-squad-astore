import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import DetailedResultCard from "@/components/exam/DetailedResultCard";
import { getResults } from "@/lib/api";

export const Route = createFileRoute("/_authenticated/results/$attemptId")({
  head: () => ({ meta: [{ title: "Test Results • Ustad AI" }] }),
  component: HistoricalResult,
});

type ResultAnswer = {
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
};

type Result = {
  attempt_id: number;
  subject: string;
  score: number;
  total_questions: number;
  percentage: number;
  answers: ResultAnswer[];
};

function HistoricalResult() {
  const { attemptId } = Route.useParams();
  const navigate = useNavigate();
  const parsedAttemptId = Number(attemptId);
  const isValidAttemptId = Number.isSafeInteger(parsedAttemptId) && parsedAttemptId > 0;
  const [result, setResult] = useState<Result | null>(null);
  const [error, setError] = useState<"unavailable" | "generic" | null>(null);
  const [loading, setLoading] = useState(isValidAttemptId);

  useEffect(() => {
    if (!isValidAttemptId) return;

    getResults(parsedAttemptId)
      .then(setResult)
      .catch((requestError: unknown) => {
        const message = requestError instanceof Error ? requestError.message : "";
        setError(/40[134]/.test(message) ? "unavailable" : "generic");
      })
      .finally(() => setLoading(false));
  }, [isValidAttemptId, parsedAttemptId]);

  if (!isValidAttemptId || error) {
    const notFound = !isValidAttemptId || error === "unavailable";
    return (
      <main className="mx-auto flex min-h-[60vh] max-w-xl items-center px-6 text-center">
        <div className="w-full rounded-3xl border border-slate-200 bg-white p-10 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h1 className="text-2xl font-bold text-slate-900 dark:text-white">
            {notFound ? "Result not found" : "Unable to load result"}
          </h1>
          <p className="mt-3 text-slate-500 dark:text-slate-400">
            {notFound
              ? "This test result does not exist or is not available to your account."
              : "Something went wrong while loading this result. Please try again."}
          </p>
          <Link
            to="/dashboard"
            className="mt-6 inline-flex rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white hover:bg-blue-700"
          >
            Back to Dashboard
          </Link>
        </div>
      </main>
    );
  }

  if (loading || !result) {
    return (
      <div className="flex h-[60vh] items-center justify-center text-slate-500">
        Loading your results...
      </div>
    );
  }

  return (
    <DetailedResultCard
      attemptId={result.attempt_id}
      score={result.score}
      total={result.total_questions}
      percentage={result.percentage}
      subject={result.subject}
      answers={result.answers}
      onRetake={() => navigate({ to: "/mock-tests" })}
    />
  );
}
