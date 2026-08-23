import { ClipboardCheck, Target, Flame, CalendarDays, ArrowUpRight } from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { PERFORMANCE_LABELS } from "@/lib/ai-presentation";

interface Props {
  testsTaken: number;
  averageScore: number;
  studyStreak?: number;
  todayGoal?: number;
}

interface CardProps {
  icon: LucideIcon;
  title: string;
  value: string | number;
  subtitle: string;
  accent: string;
}

function Card({ icon: Icon, title, value, subtitle, accent }: CardProps) {
  return (
    <div className="group relative overflow-hidden rounded-3xl border border-slate-200 bg-white p-7 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">
      {/* Glow */}

      <div
        className={`absolute -right-10 -top-10 h-32 w-32 rounded-full blur-3xl opacity-20 ${accent}`}
      />

      <div className="relative">
        {/* Top */}

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 transition-all duration-300 group-hover:scale-105 dark:bg-blue-500/10 dark:text-blue-300">
              <Icon size={24} />
            </div>

            <div>
              <p className="text-xs font-semibold uppercase tracking-[0.18em] text-slate-400">
                {title}
              </p>

              <h3 className="mt-2 text-4xl font-extrabold tracking-tight text-slate-900 dark:text-white">
                {value}
              </h3>
            </div>
          </div>

          <ArrowUpRight
            size={20}
            className="text-slate-300 transition-all duration-300 group-hover:text-blue-600"
          />
        </div>

        {/* Bottom */}

        <div className="mt-8 border-t border-slate-100 pt-4 dark:border-slate-800">
          <p className="text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>
        </div>
      </div>
    </div>
  );
}

export default function StatsGrid({ testsTaken, averageScore, studyStreak, todayGoal }: Props) {
  return (
    <div className="grid gap-6 md:grid-cols-2 2xl:grid-cols-4">
      <Card
        icon={ClipboardCheck}
        title="Tests Taken"
        value={testsTaken}
        subtitle="Total completed mock tests"
        accent="bg-blue-500"
      />

      <Card
        icon={Target}
        title={PERFORMANCE_LABELS.averageTestScore}
        value={`${averageScore}%`}
        subtitle="Mean of each completed test percentage"
        accent="bg-green-500"
      />

      <Card
        icon={Flame}
        title="Study Streak"
        value={studyStreak ?? "Soon"}
        subtitle={studyStreak ? "Keep your momentum going" : "Coming in a future update"}
        accent="bg-orange-500"
      />

      <Card
        icon={CalendarDays}
        title="Today's Goal"
        value={todayGoal ?? "Soon"}
        subtitle={todayGoal ? "MCQs planned for today" : "Coming in a future update"}
        accent="bg-purple-500"
      />
    </div>
  );
}
