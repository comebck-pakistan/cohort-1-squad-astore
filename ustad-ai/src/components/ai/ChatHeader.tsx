import { Bot, Sparkles } from "lucide-react";

interface ChatHeaderProps {
  title?: string;
  subtitle?: string;
}

export default function ChatHeader({
  title = "AI Tutor",
  subtitle = "Ask questions, revise concepts, solve MCQs, and learn with your personal AI study companion.",
}: ChatHeaderProps) {
  return (
    <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-col gap-8 p-8 lg:flex-row lg:items-center lg:justify-between">
        {/* Left */}

        <div className="flex items-center gap-5">
          <div className="flex h-16 w-16 items-center justify-center rounded-3xl bg-blue-600 text-white shadow-lg">
            <Bot size={30} />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-3xl font-bold tracking-tight text-slate-900 dark:text-white">
                {title}
              </h1>

              <span className="inline-flex items-center gap-1 rounded-full bg-blue-50 px-3 py-1 text-xs font-semibold text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
                <Sparkles size={12} />
                Beta
              </span>
            </div>

            <p className="mt-3 max-w-2xl text-base leading-7 text-slate-500 dark:text-slate-400">
              {subtitle}
            </p>
          </div>
        </div>

        {/* Right */}

        <div className="rounded-2xl border border-blue-200 bg-blue-50 px-6 py-5 dark:border-blue-800 dark:bg-blue-950/30">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-blue-600 dark:text-blue-300">
            Powered By
          </p>

          <h3 className="mt-2 text-lg font-bold text-slate-900 dark:text-white">Gemini AI</h3>

          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Personalized with your quiz performance
          </p>
        </div>
      </div>
    </div>
  );
}
