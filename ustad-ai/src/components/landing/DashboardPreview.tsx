import dashboard from "@/assets/images/dashboard-preview.png";

import {
  Brain,
  Target,
  BarChart3,
} from "lucide-react";

export default function DashboardPreview() {
  return (
    <section id="dashboard" className="relative overflow-hidden bg-gradient-to-b from-white to-blue-50 py-32 dark:from-slate-950 dark:to-slate-900">

      <div className="mx-auto max-w-7xl px-8">

        {/* Heading */}

        <div className="mx-auto max-w-3xl text-center">

          <span className="inline-flex rounded-full bg-blue-50 px-4 py-2 text-sm font-semibold text-blue-700">
              Designed for serious preparation
          </span>

          <h2 className="mt-4 text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Everything you need.
            <br />
            One beautiful dashboard.
          </h2>

          <p className="mx-auto mt-6 max-w-2xl text-lg leading-8 text-slate-600 dark:text-slate-400">
            Everything happens in one place—from AI tutoring and practice sessions to performance analytics and revision planning.
          </p>

        </div>

        {/* Dashboard */}

        <div className="relative mt-28">

          {/* Glow */}

          <div className="absolute inset-0 -z-10 overflow-hidden">

              <div className="absolute left-1/2 top-24 h-[700px] w-[700px] -translate-x-1/2 rounded-full bg-blue-500/10 blur-[180px]" />

              <div className="absolute left-20 bottom-20 h-64 w-64 rounded-full bg-cyan-400/10 blur-[120px]" />

              <div className="absolute right-20 top-32 h-56 w-56 rounded-full bg-indigo-400/10 blur-[120px]" />

          </div>

          {/* Screenshot */}

          <div className="flex items-center gap-2 border-b border-slate-200 px-6 py-4 dark:border-slate-700">

              <div className="h-3 w-3 rounded-full bg-red-400" />

              <div className="h-3 w-3 rounded-full bg-yellow-400" />

              <div className="h-3 w-3 rounded-full bg-green-400" />

          </div>

          <div className="mx-auto max-w-6xl transition-all duration-500 hover:-translate-y-2 hover:rotate-[0.3deg]">

            <img
              src={dashboard}
              alt="Ustad AI Dashboard"
              className="w-full rounded-2xl"
            />

          </div>

        </div>

        {/* Metrics */}

        {/* Product Highlights */}

        <div className="mt-20 grid grid-cols-1 gap-10 border-t border-slate-200 pt-12 md:grid-cols-3 dark:border-slate-700">

          {/* AI Tutor */}

          <div className="group text-center">

            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 transition-all duration-300 group-hover:scale-105 group-hover:bg-blue-600 group-hover:text-white dark:bg-blue-500/10 dark:text-blue-300">

              <Brain size={26} />

            </div>

            <h3 className="mt-6 text-2xl font-bold text-slate-900 dark:text-white">
              AI Tutor
            </h3>

            <p className="mt-3 leading-7 text-slate-600 dark:text-slate-400">
              Explains every mistake with simple,
              step-by-step guidance.
            </p>

          </div>

          {/* Smart Practice */}

          <div className="group text-center">

            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 transition-all duration-300 group-hover:scale-105 group-hover:bg-blue-600 group-hover:text-white dark:bg-blue-500/10 dark:text-blue-300">

              <Target size={26} />

            </div>

            <h3 className="mt-6 text-2xl font-bold text-slate-900 dark:text-white">
              Smart Practice
            </h3>

            <p className="mt-3 leading-7 text-slate-600 dark:text-slate-400">
              Practice automatically focuses on
              your weakest chapters.
            </p>

          </div>

          {/* Analytics */}

          <div className="group text-center">

            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 transition-all duration-300 group-hover:scale-105 group-hover:bg-blue-600 group-hover:text-white dark:bg-blue-500/10 dark:text-blue-300">

              <BarChart3 size={26} />

            </div>

            <h3 className="mt-6 text-2xl font-bold text-slate-900 dark:text-white">
              Progress Analytics
            </h3>

            <p className="mt-3 leading-7 text-slate-600 dark:text-slate-400">
              Know exactly where you're improving
              and what to revise next.
            </p>

          </div>

        </div>
      </div>

    </section>
  );
}