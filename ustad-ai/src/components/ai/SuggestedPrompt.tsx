import {
  ArrowRight,
} from "lucide-react";

interface SuggestedPromptProps {
  title: string;
  description?: string;
  onClick?: () => void;
}

export default function SuggestedPrompt({
  title,
  description,
  onClick,
}: SuggestedPromptProps) {
  return (
    <button
      onClick={onClick}
      className="group w-full rounded-3xl border border-slate-200 bg-white p-6 text-left shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-blue-200 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900 dark:hover:border-blue-500/30"
    >

      <div className="flex items-start justify-between gap-5">

        <div className="flex-1">

          <h3 className="text-lg font-semibold text-slate-900 transition-colors group-hover:text-blue-600 dark:text-white">

            {title}

          </h3>

          {description && (

            <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">

              {description}

            </p>

          )}

        </div>

        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-2xl bg-slate-100 text-slate-500 transition-all duration-300 group-hover:bg-blue-600 group-hover:text-white dark:bg-slate-800 dark:text-slate-400">

          <ArrowRight
            size={18}
            className="transition-transform duration-300 group-hover:translate-x-1"
          />

        </div>

      </div>

    </button>
  );
}