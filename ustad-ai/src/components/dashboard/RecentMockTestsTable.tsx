import { ArrowRight, ClipboardList } from "lucide-react";
import { Link } from "@tanstack/react-router";

export interface Attempt {
  id: number;
  subject?: string;
  score: number;
  total_questions: number;
  submitted_at?: string;
}

interface Props {
  attempts: Attempt[];
}

export default function RecentMockTestsTable({ attempts }: Props) {
  return (
    <div className="overflow-hidden rounded-[32px] border border-slate-200 bg-white shadow-sm transition-all duration-300 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">
      {/* Header */}

      <div className="flex items-center justify-between border-b border-slate-200 px-8 py-7 dark:border-slate-800">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Recent Tests</h2>

          <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
            Your latest completed mock tests.
          </p>
        </div>

        <Link
          to="/test-history"
          className="flex items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold text-blue-600 transition-all duration-300 hover:bg-blue-50 hover:gap-3 dark:hover:bg-blue-500/10"
        >
          View All
          <ArrowRight size={16} />
        </Link>
      </div>

      {attempts.length === 0 ? (
        <div className="flex flex-col items-center justify-center px-10 py-24 text-center">
          <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
            <ClipboardList size={34} />
          </div>

          <h3 className="mt-7 text-2xl font-bold text-slate-900 dark:text-white">
            No tests completed
          </h3>

          <p className="mt-3 max-w-md text-slate-500 dark:text-slate-400">
            Finish your first mock test and your performance history will automatically appear here.
          </p>

          <Link
            to="/mock-tests"
            className="mt-8 rounded-2xl bg-blue-600 px-7 py-3 font-semibold text-white transition-all duration-300 hover:-translate-y-1 hover:bg-blue-700 hover:shadow-lg"
          >
            Start Mock Test
          </Link>
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full table-fixed">
            <colgroup>
              <col className="w-[36%]" />
              <col className="w-[10%]" />
              <col className="w-[12%]" />
              <col className="w-[16%]" />
              <col className="w-[26%]" />
            </colgroup>

            {/* Header */}

            <thead>
              <tr className="border-b border-slate-200 dark:border-slate-800">
                <th className="px-8 py-5 text-left text-xs font-semibold uppercase tracking-[0.15em] text-slate-500">
                  Test
                </th>

                <th className="px-2 py-5 text-center text-xs font-semibold uppercase tracking-[0.15em] text-slate-500">
                  Score
                </th>

                <th className="px-2 py-5 text-center text-xs font-semibold uppercase tracking-[0.15em] text-slate-500">
                  Accuracy
                </th>

                <th className="px-2 py-5 text-center text-xs font-semibold uppercase tracking-[0.15em] text-slate-500">
                  Date
                </th>

                <th className="px-4 py-5 text-center text-xs font-semibold uppercase tracking-[0.15em] text-slate-500">
                  Action
                </th>
              </tr>
            </thead>

            {/* Body */}

            <tbody>
              {attempts.map((attempt) => {
                const percentage = Math.round((attempt.score / attempt.total_questions) * 100);

                return (
                  <tr
                    key={attempt.id}
                    className="border-b border-slate-100 transition-colors hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/40"
                  >
                    {/* Test */}

                    <td className="px-8 py-6">
                      <div>
                        <p className="font-semibold text-slate-900 dark:text-white">
                          {attempt.subject ?? "Subject Test"}
                        </p>

                        <p className="mt-1 text-sm text-slate-500">
                          {attempt.total_questions} Questions
                        </p>
                      </div>
                    </td>

                    {/* Score */}

                    <td className="text-center text-lg font-bold text-slate-900 dark:text-white">
                      {attempt.score}/{attempt.total_questions}
                    </td>

                    {/* Accuracy */}

                    <td
                      className={`text-center text-lg font-bold ${
                        percentage >= 80
                          ? "text-green-600"
                          : percentage >= 60
                            ? "text-amber-500"
                            : "text-red-500"
                      }`}
                    >
                      {percentage}%
                    </td>

                    {/* Date */}

                    <td className="text-center text-slate-600 dark:text-slate-400">
                      {attempt.submitted_at
                        ? new Date(attempt.submitted_at).toLocaleDateString()
                        : "-"}
                    </td>

                    {/* Status */}

                    <td className="px-4 text-center">
                      <Link
                        to="/results/$attemptId"
                        params={{ attemptId: String(attempt.id) }}
                        className="mx-auto inline-flex whitespace-nowrap items-center gap-2 rounded-xl px-3 py-2 text-sm font-semibold text-blue-600 transition hover:bg-blue-50 dark:text-blue-300 dark:hover:bg-blue-500/10"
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
      )}
    </div>
  );
}
