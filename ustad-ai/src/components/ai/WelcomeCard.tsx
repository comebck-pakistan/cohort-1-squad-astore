import {
  Brain,
  BookOpen,
  ClipboardCheck,
  Lightbulb,
  Sparkles,
} from "lucide-react";

export default function WelcomeCard() {
  const capabilities = [
    {
      icon: Brain,
      title: "Explain Concepts",
      description: "Understand difficult MDCAT topics in simple language.",
    },
    {
      icon: ClipboardCheck,
      title: "Generate MCQs",
      description: "Practice unlimited AI-generated multiple choice questions.",
    },
    {
      icon: BookOpen,
      title: "Revision Help",
      description: "Summarize chapters and revise important concepts quickly.",
    },
    {
      icon: Lightbulb,
      title: "Solve Questions",
      description: "Get step-by-step explanations for confusing MCQs.",
    },
  ];

  return (
    <div className="overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">

      {/* Hero */}

      <div className="border-b border-slate-200 bg-gradient-to-r from-blue-600 via-blue-500 to-cyan-500 px-8 py-10 text-white dark:border-slate-800">

        <div className="flex items-center gap-3">

          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-white/15 backdrop-blur">

            <Sparkles size={28} />

          </div>

          <div>

            <h2 className="text-3xl font-bold">

              Welcome to Ustad AI

            </h2>

            <p className="mt-2 max-w-2xl text-blue-100 leading-7">

              Your personal AI tutor for MDCAT preparation. Ask questions,
              revise chapters, generate practice MCQs, or understand difficult
              concepts anytime.

            </p>

          </div>

        </div>

      </div>

      {/* Capabilities */}

      <div className="grid gap-6 p-8 md:grid-cols-2">

        {capabilities.map((item) => {
          const Icon = item.icon;

          return (
            <div
              key={item.title}
              className="group rounded-2xl border border-slate-200 bg-slate-50 p-6 transition-all duration-300 hover:-translate-y-1 hover:border-blue-200 hover:bg-white hover:shadow-lg dark:border-slate-700 dark:bg-slate-800/40 dark:hover:border-blue-500/30 dark:hover:bg-slate-800"
            >

              <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">

                <Icon size={22} />

              </div>

              <h3 className="mt-5 text-lg font-bold text-slate-900 dark:text-white">

                {item.title}

              </h3>

              <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">

                {item.description}

              </p>

            </div>
          );
        })}

      </div>

      {/* Footer */}

      <div className="border-t border-slate-200 bg-slate-50 px-8 py-5 dark:border-slate-800 dark:bg-slate-900/50">

        <p className="text-center text-sm text-slate-500 dark:text-slate-400">

          💡 <span className="font-semibold">Tip:</span> Ask complete questions
          for more accurate answers. For example:
          <span className="font-medium text-slate-700 dark:text-slate-300">
            {" "}
            "Explain the cardiac cycle with a simple diagram."
          </span>

        </p>

      </div>

    </div>
  );
}