import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState, type ReactNode } from "react";

import { getInsights, type Insights } from "@/lib/api";
import { PERFORMANCE_LABELS } from "@/lib/ai-presentation";

export const Route = createFileRoute("/_authenticated/diagnostic")({
  head: () => ({ meta: [{ title: "Performance Insights • Ustad AI" }] }),
  component: PerformanceInsights,
});

function PerformanceInsights() {
  const [insights, setInsights] = useState<Insights | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    getInsights()
      .then(setInsights)
      .catch(() => setError(true))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <StatusCard>Loading your performance insights...</StatusCard>;
  if (error || !insights)
    return <StatusCard error>Unable to load performance insights.</StatusCard>;

  return (
    <main className="mx-auto w-full max-w-6xl space-y-8">
      <header>
        <p className="text-sm font-semibold uppercase tracking-wider text-blue-600">
          Deterministic quiz analytics
        </p>
        <h1 className="mt-2 text-3xl font-extrabold text-slate-900 dark:text-white">
          Performance Insights
        </h1>
        <p className="mt-2 text-slate-500 dark:text-slate-400">
          Calculated from your completed tests—not estimated by AI.
        </p>
      </header>

      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Metric label="Tests taken" value={insights.overall.tests_taken} />
        <Metric label="Questions answered" value={insights.overall.total_answered} />
        <Metric label="Correct answers" value={insights.overall.total_correct} />
        <Metric
          label={PERFORMANCE_LABELS.overallQuestionAccuracy}
          value={`${insights.overall.overall_question_accuracy}%`}
        />
      </section>

      <InsightSection title="Subject performance">
        {insights.subjects.length ? (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {insights.subjects.map((subject) => (
              <PerformanceRow key={subject.subject} item={subject} />
            ))}
          </div>
        ) : (
          <EmptyState />
        )}
      </InsightSection>

      <InsightSection title="Reliable weak topics">
        {insights.weak_topics.length ? (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {insights.weak_topics.map((topic) => (
              <PerformanceRow key={`${topic.subject}-${topic.topic}`} item={topic} showTopic />
            ))}
          </div>
        ) : (
          <EmptyState message="No reliable weak topics yet. Keep testing to build a clearer picture." />
        )}
      </InsightSection>

      <InsightSection title="Recent performance">
        {insights.recent_performance.length ? (
          <div className="divide-y divide-slate-200 dark:divide-slate-800">
            {insights.recent_performance.map((attempt) => (
              <Link
                key={attempt.attempt_id}
                to="/results/$attemptId"
                params={{ attemptId: String(attempt.attempt_id) }}
                className="flex items-center justify-between gap-4 py-4 first:pt-0 last:pb-0"
              >
                <div>
                  <p className="font-semibold text-slate-900 dark:text-white">
                    {attempt.subject ?? "Mixed test"}
                  </p>
                  <p className="text-sm text-slate-500">
                    {attempt.score ?? 0} / {attempt.total_questions ?? 0} correct
                  </p>
                </div>
                <span className="font-bold text-blue-600">{attempt.percentage}%</span>
              </Link>
            ))}
          </div>
        ) : (
          <EmptyState />
        )}
      </InsightSection>
    </main>
  );
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
      <p className="text-sm text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-extrabold text-slate-900 dark:text-white">{value}</p>
    </div>
  );
}

function InsightSection({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-3xl border border-slate-200 bg-white p-6 dark:border-slate-800 dark:bg-slate-900">
      <h2 className="mb-5 text-xl font-bold text-slate-900 dark:text-white">{title}</h2>
      {children}
    </section>
  );
}

function PerformanceRow({
  item,
  showTopic = false,
}: {
  item: Insights["subjects"][number];
  showTopic?: boolean;
}) {
  return (
    <div className="flex items-center justify-between gap-4 py-4 first:pt-0 last:pb-0">
      <div>
        <p className="font-semibold text-slate-900 dark:text-white">
          {item.subject}
          {showTopic && item.topic ? ` · ${item.topic}` : ""}
        </p>
        <p className="text-sm text-slate-500">
          {item.correct} / {item.attempted} correct · {item.incorrect} incorrect
        </p>
      </div>
      <span className="font-bold text-blue-600">{item.accuracy}%</span>
    </div>
  );
}

function EmptyState({
  message = "Complete a test to see performance data.",
}: {
  message?: string;
}) {
  return <p className="text-slate-500 dark:text-slate-400">{message}</p>;
}

function StatusCard({ children, error = false }: { children: ReactNode; error?: boolean }) {
  return (
    <div
      className={`mx-auto max-w-3xl rounded-3xl border p-10 text-center ${
        error
          ? "border-red-200 bg-red-50 text-red-700 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-300"
          : "border-slate-200 bg-white text-slate-500 dark:border-slate-800 dark:bg-slate-900"
      }`}
    >
      {children}
    </div>
  );
}
