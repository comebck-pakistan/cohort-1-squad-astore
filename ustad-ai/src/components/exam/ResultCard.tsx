import {
  Trophy,
  Target,
  RotateCcw,
  Home,
  CheckCircle2,
  Award,
  BookOpen,
} from "lucide-react";

import { Link } from "@tanstack/react-router";

interface ResultCardProps {
  score: number;
  total: number;

  subject?: string;

  onRetake?: () =>void;
}

export default function ResultCard({
  score,
  total,
  subject,
  onRetake,
}: ResultCardProps) {

  const percentage =
    total === 0
      ? 0
      : Math.round((score / total) * 100);

  function getMessage() {
    if (percentage >= 85)
      return "Excellent work! Keep it up.";

    if (percentage >= 70)
      return "Great job! You're improving consistently.";

    if (percentage >= 50)
      return "Good effort. Focus on your weaker areas.";

    return "Keep practicing. You'll improve with consistency.";
  }

  function getPerformance() {
    if (percentage >= 90)
      return "Outstanding";

    if (percentage >= 80)
      return "Excellent";

    if (percentage >= 70)
      return "Great";

    if (percentage >= 60)
      return "Good";

    if (percentage >= 40)
      return "Fair";

    return "Needs Practice";
  }

  return (
    <div className="mx-auto w-full max-w-4xl rounded-3xl border border-slate-200 bg-white p-10 shadow-sm dark:border-slate-800 dark:bg-slate-900">

      {/* Trophy */}

      <div className="mx-auto flex h-24 w-24 items-center justify-center rounded-full bg-blue-100 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">

        <Trophy size={42} />

      </div>

      {/* Heading */}

      <div className="mt-6 text-center">

        <h1 className="text-4xl font-extrabold text-slate-900 dark:text-white">

          {subject ?? "Mock"} Test Completed

        </h1>

        <p className="mt-3 text-lg text-slate-500 dark:text-slate-400">

          {getMessage()}

        </p>

      </div>

      {/* Score */}

      <div className="mt-10 rounded-3xl bg-slate-50 p-10 text-center dark:bg-slate-800">

        <p className="text-sm font-semibold uppercase tracking-[0.25em] text-slate-500">

          Your Score

        </p>

        <h2 className="mt-3 text-7xl font-extrabold text-slate-900 dark:text-white">

          {score}

          <span className="text-4xl font-semibold text-slate-400">

            /{total}

          </span>

        </h2>

        <div className="mt-8 inline-flex items-center gap-2 rounded-full bg-blue-600 px-6 py-3 text-white">

          <Target size={18} />

          <span className="font-semibold">

            {percentage}% Accuracy

          </span>

        </div>

      </div>

      {/* Statistics */}

      <div className="mt-10 grid gap-6 md:grid-cols-3">

        <div className="rounded-2xl border border-slate-200 p-6 text-center dark:border-slate-700">

          <Target
            className="mx-auto text-blue-600"
            size={24}
          />

          <p className="mt-3 text-sm text-slate-500">

            Accuracy

          </p>

          <h3 className="mt-1 text-3xl font-bold">

            {percentage}%

          </h3>

        </div>

        <div className="rounded-2xl border border-slate-200 p-6 text-center dark:border-slate-700">

          <BookOpen
            className="mx-auto text-blue-600"
            size={24}
          />

          <p className="mt-3 text-sm text-slate-500">

            Questions

          </p>

          <h3 className="mt-1 text-3xl font-bold">

            {total}

          </h3>

        </div>

        <div className="rounded-2xl border border-slate-200 p-6 text-center dark:border-slate-700">

          <CheckCircle2
            className="mx-auto text-green-600"
            size={24}
          />

          <p className="mt-3 text-sm text-slate-500">

            Correct

          </p>

          <h3 className="mt-1 text-3xl font-bold">

            {score}

          </h3>

        </div>

      </div>

      {/* Performance */}

      <div className="mt-8 flex items-center justify-center">

        <div className="inline-flex items-center gap-3 rounded-full bg-amber-50 px-6 py-3 text-amber-700 dark:bg-amber-500/10 dark:text-amber-300">

          <Award size={18} />

          <span className="font-semibold">

            Performance: {getPerformance()}

          </span>

        </div>

      </div>

      {/* Buttons */}

      <div className="mt-12 flex flex-col gap-4 sm:flex-row">

        <button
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