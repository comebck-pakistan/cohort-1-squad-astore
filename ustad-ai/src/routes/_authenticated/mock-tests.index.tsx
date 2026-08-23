import { createFileRoute, Link } from "@tanstack/react-router";
import {
  BookOpen,
  Brain,
  Trophy,
  ArrowRight,
} from "lucide-react";

import SectionHeader from "@/components/dashboard/SectionHeader";

export const Route = createFileRoute("/_authenticated/mock-tests/")({
  head: () => ({
    meta: [
      {
        title: "Take a Test • Ustad AI",
      },
    ],
  }),
  component: MockTests,
});

function MockTests() {
  return (
    <div>
      <SectionHeader
        title="Take a Test"
        description="Choose how you'd like to practice today."
      />

      <div className="mt-8 grid gap-8 xl:grid-cols-3">

        {/* SUBJECT TEST */}
        <div className="flex h-full flex-col rounded-3xl border border-slate-200 bg-white p-8 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 dark:bg-blue-500/10 dark:text-blue-300">
            <BookOpen size={28} />
          </div>

          <h2 className="mt-6 text-2xl font-bold text-slate-900 dark:text-white">
            Subject Test
          </h2>

          <p className="mt-3 leading-7 text-slate-600 dark:text-slate-400">
            Practice one subject with randomly selected MCQs from the
            question bank.
          </p>

          <div className="mt-8 space-y-4 rounded-2xl bg-slate-50 p-6 dark:bg-slate-800/40">
            <div className="flex justify-between">
              <span>Questions</span>
              <span className="font-semibold">Custom</span>
            </div>
            <div className="flex justify-between">
              <span>Subject</span>
              <span className="font-semibold">One</span>
            </div>
            <div className="flex justify-between">
              <span>Time</span>
              <span className="font-semibold">Custom</span>
            </div>
          </div>

          <div className="mt-auto pt-8">
            <Link
              to="/config"
              search={{ type: "subject" }}
              className="flex w-full items-center justify-center gap-2 rounded-2xl bg-blue-600 px-6 py-4 font-semibold text-white transition hover:bg-blue-700"
            >
              Start
              <ArrowRight size={18} />
            </Link>
          </div>
        </div>

        {/* TOPIC TEST */}
        <div className="flex h-full flex-col rounded-3xl border border-slate-200 bg-white p-8 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-50 text-violet-600 dark:bg-violet-500/10 dark:text-violet-300">
            <Brain size={28} />
          </div>

          <h2 className="mt-6 text-2xl font-bold text-slate-900 dark:text-white">
            Topic Test
          </h2>

          <p className="mt-3 leading-7 text-slate-600 dark:text-slate-400">
            Focus on a specific topic and strengthen your weakest
            concepts.
          </p>

          <div className="mt-8 space-y-4 rounded-2xl bg-slate-50 p-6 dark:bg-slate-800/40">
            <div className="flex justify-between">
              <span>Questions</span>
              <span className="font-semibold">Custom</span>
            </div>
            <div className="flex justify-between">
              <span>Topic</span>
              <span className="font-semibold">One</span>
            </div>
            <div className="flex justify-between">
              <span>Time</span>
              <span className="font-semibold">Custom</span>
            </div>
          </div>

          <div className="mt-auto pt-8">
            <Link
              to="/config"
              search={{ type: "topic" }}
              className="flex w-full items-center justify-center gap-2 rounded-2xl bg-violet-600 px-6 py-4 font-semibold text-white transition hover:bg-violet-700"
            >
              Start
              <ArrowRight size={18} />
            </Link>
          </div>
        </div>

        {/* FULL MOCK TEST */}
        <div className="flex h-full flex-col rounded-3xl border border-slate-200 bg-white p-8 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">
          <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-amber-50 text-amber-600 dark:bg-amber-500/10 dark:text-amber-300">
            <Trophy size={28} />
          </div>

          <h2 className="mt-6 text-2xl font-bold text-slate-900 dark:text-white">
            Full Mock Test
          </h2>

          <p className="mt-3 leading-7 text-slate-600 dark:text-slate-400">
            Simulate the complete MDCAT experience under exam
            conditions.
          </p>

          <div className="mt-8 space-y-4 rounded-2xl bg-slate-50 p-6 dark:bg-slate-800/40">
            <div className="flex justify-between">
              <span>Questions</span>
              <span className="font-semibold">180</span>
            </div>

            <div className="flex justify-between">
              <span>Subjects</span>
              <span className="font-semibold">Mixed</span>
            </div>

            <div className="flex justify-between">
              <span>Time</span>
              <span className="font-semibold">180 minutes</span>
            </div>
          </div>

          <div className="mt-auto pt-8">
            <Link
              to="/config"
              search={{ type: "full" }}
              className="flex w-full items-center justify-center gap-2 rounded-2xl bg-amber-500 px-6 py-4 font-semibold text-white transition hover:bg-amber-600"
            >
              Start
              <ArrowRight size={18} />
            </Link>
          </div>
        </div>

      </div>
    </div>
  );
}
