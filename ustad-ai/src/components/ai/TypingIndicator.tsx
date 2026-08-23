import { Bot } from "lucide-react";

export default function TypingIndicator() {
  return (
    <div className="flex items-start gap-4">

      {/* Avatar */}

      <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-2xl bg-blue-600 text-white shadow-md">

        <Bot size={20} />

      </div>

      {/* Bubble */}

      <div className="rounded-3xl border border-slate-200 bg-white px-6 py-5 shadow-sm dark:border-slate-700 dark:bg-slate-900">

        <div className="mb-3 text-xs font-bold uppercase tracking-[0.18em] text-slate-400">

          Ustad AI

        </div>

        <div className="flex items-center gap-2">

          <span
            className="h-3 w-3 animate-bounce rounded-full bg-blue-500"
            style={{
              animationDelay: "0ms",
            }}
          />

          <span
            className="h-3 w-3 animate-bounce rounded-full bg-blue-500"
            style={{
              animationDelay: "150ms",
            }}
          />

          <span
            className="h-3 w-3 animate-bounce rounded-full bg-blue-500"
            style={{
              animationDelay: "300ms",
            }}
          />

        </div>

      </div>

    </div>
  );
}