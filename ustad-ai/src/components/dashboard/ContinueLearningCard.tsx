import { ArrowRight, Clock3, BookOpen } from "lucide-react";

interface ContinueLearningCardProps {
  subject: string;
  chapter: string;
  progress: number;
  timeLeft: string;
}

export default function ContinueLearningCard({
  subject,
  chapter,
  progress,
  timeLeft,
}: ContinueLearningCardProps) {
  return (
    <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">

      {/* Top Accent */}

      <div className="h-2 bg-gradient-to-r from-blue-600 via-cyan-500 to-blue-400" />

      <div className="p-8">

        {/* Label */}

        <span className="inline-flex items-center gap-2 rounded-full bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">

          <BookOpen size={16} />

          Continue Learning

        </span>

        {/* Chapter */}

        <h2 className="mt-8 text-3xl font-extrabold text-slate-900 dark:text-white">
          {subject}
        </h2>

        <p className="mt-2 text-lg text-slate-500 dark:text-slate-400">
          {chapter}
        </p>

        {/* Progress */}

        <div className="mt-8">

          <div className="mb-3 flex items-center justify-between">

            <span className="text-sm font-medium text-slate-500">
              Progress
            </span>

            <span className="text-sm font-semibold text-blue-600">
              {progress}%
            </span>

          </div>

          <div className="h-3 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">

            <div
              className="h-full rounded-full bg-gradient-to-r from-blue-600 to-cyan-500 transition-all duration-700"
              style={{
                width: `${progress}%`,
              }}
            />

          </div>

        </div>

        {/* Bottom */}

        <div className="mt-8 flex items-center justify-between">

          <div className="flex items-center gap-2 text-slate-500 dark:text-slate-400">

            <Clock3 size={18} />

            <span>{timeLeft} remaining</span>

          </div>

          <button className="flex items-center gap-2 rounded-2xl bg-blue-600 px-6 py-3 font-semibold text-white transition-all duration-300 hover:-translate-y-0.5 hover:bg-blue-700 hover:shadow-lg">

            Resume

            <ArrowRight size={18} />

          </button>

        </div>

      </div>

    </div>
  );
}