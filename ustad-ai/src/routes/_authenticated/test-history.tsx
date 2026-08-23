import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowRight, ClipboardList } from "lucide-react";
import { useEffect, useState } from "react";

import SectionHeader from "@/components/dashboard/SectionHeader";
import { getAttempts } from "@/lib/api";

export const Route = createFileRoute("/_authenticated/test-history")({
  head: () => ({ meta: [{ title: "Test History • Ustad AI" }] }),
  component: TestHistory,
});

type Attempt = {
  id: number;
  subject: string;
  score: number;
  total_questions: number;
  submitted_at: string;
};

type HistoryResponse = {
  attempts: Attempt[];
  total: number;
  limit: number;
  offset: number;
  has_more: boolean;
};

const PAGE_SIZE = 20;

function TestHistory() {
  const [attempts, setAttempts] = useState<Attempt[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [hasMore, setHasMore] = useState(false);
  const [error, setError] = useState(false);

  async function load(offset: number) {
    if (offset === 0) {
      setLoading(true);
    } else {
      setLoadingMore(true);
    }
    setError(false);
    try {
      const data = (await getAttempts(PAGE_SIZE, offset)) as HistoryResponse;
      setAttempts((current) => (offset === 0 ? data.attempts : [...current, ...data.attempts]));
      setHasMore(data.has_more);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }

  useEffect(() => {
    void load(0);
  }, []);

  return (
    <main className="mx-auto w-full max-w-[1600px] space-y-8 px-8 py-10">
      <SectionHeader title="Test History" description="Review all of your completed mock tests." />

      <div className="overflow-hidden rounded-[32px] border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        {loading ? (
          <div className="px-10 py-24 text-center text-slate-500">Loading your test history...</div>
        ) : error && attempts.length === 0 ? (
          <div className="px-10 py-24 text-center">
            <p className="text-slate-600 dark:text-slate-300">Unable to load your test history.</p>
            <button
              type="button"
              onClick={() => void load(0)}
              className="mt-5 rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white hover:bg-blue-700"
            >
              Try Again
            </button>
          </div>
        ) : attempts.length === 0 ? (
          <div className="flex flex-col items-center px-10 py-24 text-center">
            <ClipboardList className="text-blue-600" size={36} />
            <h2 className="mt-5 text-2xl font-bold text-slate-900 dark:text-white">
              No tests completed
            </h2>
            <p className="mt-2 text-slate-500">Your completed tests will appear here.</p>
            <Link
              to="/mock-tests"
              className="mt-6 rounded-xl bg-blue-600 px-5 py-3 font-semibold text-white hover:bg-blue-700"
            >
              Start Mock Test
            </Link>
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full">
                <thead>
                  <tr className="border-b border-slate-200 dark:border-slate-800">
                    {["Test", "Score", "Accuracy", "Date", "Action"].map((heading) => (
                      <th
                        key={heading}
                        className={`${heading === "Test" ? "text-left" : "text-center"} px-6 py-5 text-xs font-semibold uppercase tracking-[0.15em] text-slate-500`}
                      >
                        {heading}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {attempts.map((attempt) => {
                    const percentage = Math.round(
                      attempt.total_questions > 0
                        ? (attempt.score / attempt.total_questions) * 100
                        : 0,
                    );
                    return (
                      <tr
                        key={attempt.id}
                        className="border-b border-slate-100 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/40"
                      >
                        <td className="px-6 py-6">
                          <p className="font-semibold text-slate-900 dark:text-white">
                            {attempt.subject ?? "Subject Test"}
                          </p>
                          <p className="mt-1 text-sm text-slate-500">
                            {attempt.total_questions} Questions
                          </p>
                        </td>
                        <td className="px-6 text-center font-bold">
                          {attempt.score}/{attempt.total_questions}
                        </td>
                        <td className="px-6 text-center font-bold">{percentage}%</td>
                        <td className="px-6 text-center text-slate-600 dark:text-slate-400">
                          {new Date(attempt.submitted_at).toLocaleDateString()}
                        </td>
                        <td className="px-6 text-center">
                          <Link
                            to="/results/$attemptId"
                            params={{ attemptId: String(attempt.id) }}
                            className="inline-flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold text-blue-600 hover:bg-blue-50 dark:text-blue-300 dark:hover:bg-blue-500/10"
                          >
                            View Results <ArrowRight size={15} />
                          </Link>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
            <div className="px-6 py-6 text-center">
              {error && (
                <p className="mb-3 text-sm text-red-600">
                  Could not load more tests. Please try again.
                </p>
              )}
              {hasMore && (
                <button
                  type="button"
                  disabled={loadingMore}
                  onClick={() => void load(attempts.length)}
                  className="rounded-xl border border-slate-300 px-5 py-3 font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
                >
                  {loadingMore ? "Loading..." : "Load More"}
                </button>
              )}
            </div>
          </>
        )}
      </div>
    </main>
  );
}
