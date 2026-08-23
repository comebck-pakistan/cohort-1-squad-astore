interface Props {
  value: number;
  current: number;
  total: number;
}

export default function ProgressBar({
  current,
  total,
}: Props) {
  const percentage =
    total === 0 ? 0 : (current / total) * 100;

  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-sm dark:border-slate-800 dark:bg-slate-900">

      {/* Header */}

      <div className="mb-4 flex items-center justify-between">

        <div>

          <h3 className="text-lg font-semibold text-slate-900 dark:text-white">
            Test Progress
          </h3>

          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Keep going. You're making progress.
          </p>

        </div>

        <span className="rounded-full bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">

          {current} / {total}

        </span>

      </div>

      {/* Progress */}

      <div className="h-3 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">

        <div
          className="h-full rounded-full bg-gradient-to-r from-blue-600 via-sky-500 to-cyan-400 transition-all duration-500"
          style={{
            width: `${percentage}%`,
          }}
        />

      </div>

      {/* Footer */}

      <div className="mt-4 flex items-center justify-between text-sm">

        <span className="text-slate-500 dark:text-slate-400">
          {Math.round(percentage)}% completed
        </span>

        <span className="font-medium text-slate-900 dark:text-white">
          {total - current} remaining
        </span>

      </div>

    </div>
  );
}