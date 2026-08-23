import type { ReactNode } from "react";

interface QuestionCardProps {
  questionNumber: number;
  totalQuestions: number;

  subject: string;
  topic: string;
  question: string;

  children: ReactNode;
}

export default function QuestionCard({
  questionNumber,
  totalQuestions,
  subject,
  topic,
  question,
  children,
}: QuestionCardProps) {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">

      {/* Header */}

      <div className="flex items-center justify-between">

        <div>

          <span className="rounded-full bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
            Question {questionNumber} of {totalQuestions}
          </span>

          <div className="mt-4 flex items-center gap-2">
            <span className="rounded-full bg-blue-50 px-3 py-1 text-sm font-semibold text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
              {subject}
            </span>

            <span className="rounded-full bg-slate-100 px-3 py-1 text-sm font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {topic}
            </span>
          </div>

        </div>

      </div>

      {/* Question */}

      <h2 className="mt-8 text-2xl font-bold leading-9 text-slate-900 dark:text-white">
        {question}
      </h2>

      {/* Options */}

      <div className="mt-10 space-y-4">
        {children}
      </div>

    </div>
  );
}