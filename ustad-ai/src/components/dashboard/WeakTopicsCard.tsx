import { Target, ArrowRight, Sparkles } from "lucide-react";

import { Link } from "@tanstack/react-router";

interface Topic {
  subject: string;
  topic: string;
  attempted: number;
  correct: number;
  accuracy: number;
}

interface Props {
  topics?: Topic[];
  loading?: boolean;
  error?: boolean;
}

export default function WeakTopicsCard({ topics = [], loading = false, error = false }: Props) {
  const hasTopics = topics.length > 0;

  return (
    <div className="flex h-full flex-col rounded-3xl border border-slate-200 bg-white shadow-sm transition-all duration-300 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">
      {/* Header */}

      <div className="border-b border-slate-200 p-6 dark:border-slate-800">
        <div className="flex items-start justify-between gap-4">
          <div className="flex gap-4">
            <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-amber-50 text-amber-600 dark:bg-amber-500/10 dark:text-amber-300">
              <Target size={22} />
            </div>

            <div>
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Weak Topics</h2>

              <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">
                Based on topics with at least three answered questions.
              </p>
            </div>
          </div>

          <Link
            to="/mock-tests"
            className="flex shrink-0 items-center gap-2 text-sm font-semibold text-blue-600 transition hover:gap-3"
          >
            Practice
            <ArrowRight size={16} />
          </Link>
        </div>
      </div>

      {/* Body */}

      {loading ? (
        <div className="p-8 text-center text-slate-500 dark:text-slate-400">
          Loading performance insights...
        </div>
      ) : error ? (
        <div className="p-8 text-center text-red-600 dark:text-red-300">
          We could not load weak-topic insights. Your other dashboard data is still available.
        </div>
      ) : hasTopics ? (
        <div className="flex-1 space-y-6 p-6">
          {topics.map((topic) => (
            <div key={topic.topic}>
              <div className="mb-2 flex items-center justify-between">
                <span className="font-semibold text-slate-900 dark:text-white">
                  {topic.subject} · {topic.topic}
                </span>

                <span className="text-sm font-medium text-slate-500">{topic.accuracy}%</span>
              </div>

              <p className="mb-2 text-sm text-slate-500 dark:text-slate-400">
                {topic.correct} / {topic.attempted} correct
              </p>

              <div className="h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-amber-500 via-orange-500 to-red-500"
                  style={{
                    width: `${topic.accuracy}%`,
                  }}
                />
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="flex flex-1 items-center justify-center p-6">
          <div className="w-full rounded-3xl border border-dashed border-slate-200 bg-slate-50 p-8 text-center dark:border-slate-700 dark:bg-slate-800/30">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
              <Sparkles size={24} />
            </div>

            <h3 className="mt-5 text-xl font-bold text-slate-900 dark:text-white">
              Not enough data yet
            </h3>

            <p className="mt-3 text-sm leading-7 text-slate-500 dark:text-slate-400">
              No reliable weak topics are available yet. Keep testing to build a clearer picture; a
              topic needs at least three answers and accuracy below 70% to appear here.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
