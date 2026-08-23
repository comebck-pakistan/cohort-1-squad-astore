import {
  BookOpen,
  Compass,
  TrendingDown,
  Brain,
} from "lucide-react";

const problems = [
  {
    icon: BookOpen,
    title: "Too many resources",
    description:
      "Switching between textbooks, YouTube lectures, notes and MCQ books wastes valuable study time.",
  },
  {
    icon: Compass,
    title: "No clear study direction",
    description:
      "Students often don't know which chapter deserves attention next or how to structure their preparation.",
  },
  {
    icon: TrendingDown,
    title: "Weak topics stay hidden",
    description:
      "Solving hundreds of MCQs means little if you never identify your recurring mistakes.",
  },
  {
    icon: Brain,
    title: "No personalized guidance",
    description:
      "Everyone studies differently, yet most preparation follows the exact same routine.",
  },
];

export default function ProblemSection() {
  return (
    <section className="relative overflow-hidden bg-gradient-to-b from-white via-slate-50/40 to-white py-32 dark:from-slate-950 dark:via-slate-900 dark:to-slate-950">
      <div className="mx-auto max-w-7xl px-8">
        <div className="mb-5 flex justify-center">
            <span className="rounded-full bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700">
                THE PROBLEM
            </span>
        </div>
        {/* Heading */}

        <div className="mx-auto max-w-2xl text-center">
          <h2 className="text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Preparing for MDCAT shouldn't feel this overwhelming.
          </h2>

          <p className="mt-8 text-lg leading-8 text-slate-600 dark:text-slate-400">
            Every year, thousands of students spend countless hours switching
            between books, YouTube videos, notes and MCQ books—yet still wonder
            if they're studying the right way.
          </p>
        </div>

        {/* Cards */}

        <div className="mt-24 grid gap-8 md:grid-cols-2">
          {problems.map((problem) => {
            const Icon = problem.icon;

            return (
              <div
                key={problem.title}
                className="group rounded-[28px] border border-slate-200 bg-white p-8 shadow-[0_10px_40px_rgba(15,23,42,0.06)] transition-all duration-300 hover:-translate-y-1 hover:shadow-[0_20px_60px_rgba(37,99,235,0.12)] dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 transition-all duration-300 group-hover:scale-105 group-hover:bg-blue-100 dark:bg-blue-500/15 dark:text-blue-400">
                  <Icon size={28} strokeWidth={2} />
                </div>

                <h3 className="mt-6 text-[26px] font-bold text-slate-900 dark:text-white">
                  {problem.title}
                </h3>

                <p className="mt-4 leading-7 text-slate-600 dark:text-slate-400">
                  {problem.description}
                </p>
              </div>
            );
          })}
        </div>

        {/* Bottom Statement */}

        <div className="mx-auto mt-28 max-w-3xl text-center">
          <div className="mx-auto mb-10 h-px w-48 bg-gradient-to-r from-transparent via-blue-600 to-transparent" />

          <h3 className="text-4xl font-bold tracking-tight text-slate-900 dark:text-white">
            That's why we built Ustad AI.
          </h3>

          <p className="mx-auto mt-6 max-w-2xl text-lg leading-8 text-slate-600 dark:text-slate-400">
            One platform to help you practice smarter, identify weak topics,
            receive personalized guidance, and improve every day.
          </p>
        </div>
      </div>
      {/* Background Glow */}

      <div className="absolute inset-0 -z-10 flex justify-center">
        <div className="h-[650px] w-[650px] rounded-full bg-blue-500/5 blur-[160px]" />
      </div>
    </section>

  );
}