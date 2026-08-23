import {
  ClipboardCheck,
  CalendarDays,
  BookOpen,
  Bot,
  BarChart3,
} from "lucide-react";

import { Link } from "@tanstack/react-router";

const workflow = [
  {
    number: "01",
    title: "Discover Your Starting Point",
    description:
      "Start with a quick assessment to identify your strengths and the topics that need the most attention.",
    icon: ClipboardCheck,
  },
  {
    number: "02",
    title: "Get a Personalized Study Plan",
    description:
      "Receive a study roadmap based on your exam date, available study time and performance.",
    icon: CalendarDays,
  },
  {
    number: "03",
    title: "Practice Intelligently",
    description:
      "Solve topic-wise practice questions and full-length mock tests designed to build confidence.",
    icon: BookOpen,
  },
  {
    number: "04",
    title: "Learn Faster with AI",
    description:
      "Get instant explanations for every mistake and ask questions whenever you're stuck.",
    icon: Bot,
  },
  {
    number: "05",
    title: "See Yourself Improve",
    description:
      "Monitor your accuracy, identify weak topics and watch your preparation improve over time.",
    icon: BarChart3,
  },
];

export default function FeaturesSection() {
  return (
    <section id="workflow" className="bg-slate-50 py-32 dark:bg-slate-900/40">
      <div className="mx-auto max-w-7xl px-8">

        {/* Heading */}

        <div className="grid gap-16 lg:grid-cols-[0.9fr_1.1fr]">

          {/* Left */}

          <div className="lg:sticky lg:top-32 h-fit">

            <span className="rounded-full border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 dark:border-blue-500/20 dark:bg-blue-500/10 dark:text-blue-300">
              How USTAD AI Works
            </span>

            <h2 className="mt-8 text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              Everything you need.
              One guided workflow.
            </h2>

            <p className="mt-8 text-lg leading-8 text-slate-600 dark:text-slate-400">
              Everything works together to help you prepare more effectively—
              from understanding your current level to improving every single day.
            </p>

            <div className="mt-10 flex items-center gap-4">
            <Link
              to="/auth"
              className="flex items-center gap-2 rounded-full bg-blue-600 px-8 py-4 font-semibold text-white shadow-lg transition-all duration-300 hover:-translate-y-1 hover:bg-blue-700 hover:shadow-xl"
            >
              Start Preparing
            </Link>
            </div>

          </div>

          {/* Right Timeline */}

          <div className="relative">

            <div className="absolute left-8 top-8 bottom-8 w-px bg-gradient-to-b from-blue-500 via-blue-300 to-transparent dark:bg-blue-700/40" />

            <div className="space-y-8">

              {workflow.map((step) => {
                const Icon = step.icon;

                return (
                  <div
                    key={step.number}
                    className="relative flex gap-6"
                  >

                    {/* Number */}

                    <div className="relative z-10 flex h-16 w-16 shrink-0 items-center justify-center rounded-full bg-blue-600 text-xl font-bold text-white shadow-lg">

                      {step.number}

                    </div>

                    {/* Card */}

                    <div className="flex-1 rounded-[28px] border hover:border-blue-200 bg-white p-8 shadow-[0_10px_40px_rgba(15,23,42,0.05)] transition-all duration-300 hover:-translate-y-1 hover:shadow-[0_20px_60px_rgba(37,99,235,0.10)] dark:border-slate-800 dark:bg-slate-950">

                      <div className="flex items-center gap-4">

                        <div className="flex h-14 w-14 items-center justify-center rounded-xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">

                          <Icon size={22} />

                        </div>

                        <h3 className="text-2xl font-bold text-slate-900 dark:text-white">

                          {step.title}

                        </h3>

                      </div>

                      <p className="mt-5 leading-7 text-slate-600 dark:text-slate-400">

                        {step.description}

                      </p>

                    </div>

                  </div>
                );
              })}

            </div>

          </div>

        </div>

        {/* Bottom Statement */}

        <div className="mx-auto mt-24 max-w-3xl text-center">

          <div className="mx-auto mb-10 h-px w-40 bg-gradient-to-r from-transparent via-blue-500 to-transparent" />

          <h3 className="text-4xl font-bold tracking-tight text-slate-900 dark:text-white">
            Your preparation evolves with you.
          </h3>

          <p className="mt-6 text-lg leading-8 text-slate-600 dark:text-slate-400">
            No manual planning. No spreadsheets. No guesswork.
            Just focused preparation that adapts to your progress.
          </p>

        </div>

      </div>
    </section>
  );
}