import {
  BookOpen,
  Clock3,
  GraduationCap,
} from "lucide-react";

interface TestHeaderProps {
  title: string;
  exam: string;
  totalQuestions: number;
  answeredQuestions: number;
  timeLeft: string;
}

export default function TestHeader({
  title,
  exam,
  totalQuestions,
  answeredQuestions,
  timeLeft,
}: TestHeaderProps) {
  return (
    <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">

      {/* Header */}

      <div className="flex flex-col gap-8 p-8 lg:flex-row lg:items-center lg:justify-between">

        {/* Left */}

        <div>

          <div className="flex items-center gap-3">

            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-lg">

              <BookOpen size={26} />

            </div>

            <div>

              <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
                {title}
              </h1>

              <div className="mt-2 flex flex-wrap items-center gap-4 text-sm text-slate-500 dark:text-slate-400">

                <div className="flex items-center gap-2">

                  <GraduationCap size={16} />

                  {exam}

                </div>

                <div>

                  {totalQuestions} Questions

                </div>

              </div>

            </div>

          </div>

        </div>

        {/* Right */}

        <div className="flex flex-wrap items-center gap-4">

          {/* Answered */}

          <div className="rounded-2xl border border-slate-200 bg-slate-50 px-6 py-4 dark:border-slate-700 dark:bg-slate-800">

            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">

              Answered

            </p>

            <h3 className="mt-1 text-2xl font-bold text-slate-900 dark:text-white">

              {answeredQuestions}
              <span className="text-base font-medium text-slate-400">
                {" "}
                / {totalQuestions}
              </span>

            </h3>

          </div>

          {/* Timer */}

          <div className="rounded-2xl border border-blue-200 bg-blue-50 px-6 py-4 dark:border-blue-800 dark:bg-blue-950/30">

            <div className="flex items-center gap-2 text-blue-600 dark:text-blue-300">

              <Clock3 size={18} />

              <span className="text-xs font-semibold uppercase tracking-wider">

                Remaining

              </span>

            </div>

            <h3 className="mt-1 font-mono text-2xl font-bold text-slate-900 dark:text-white">

              {timeLeft}

            </h3>

          </div>

        </div>

      </div>

    </div>
  );
}