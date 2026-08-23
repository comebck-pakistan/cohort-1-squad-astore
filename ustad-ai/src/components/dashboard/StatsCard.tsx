import type { LucideIcon } from "lucide-react";

interface StatsCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
}

export default function StatsCard({
  title,
  value,
  subtitle,
  icon: Icon,
}: StatsCardProps) {
  return (
    <div className="group rounded-3xl border border-slate-200 bg-white p-6 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-xl dark:border-slate-800 dark:bg-slate-900">

      {/* Icon */}

      <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-blue-50 text-blue-600 transition-transform duration-300 group-hover:scale-105 dark:bg-blue-500/10 dark:text-blue-300">

        <Icon size={24} />

      </div>

      {/* Title */}

      <p className="mt-6 text-xs font-semibold uppercase tracking-[0.22em] text-slate-400">

        {title}

      </p>

      {/* Value */}

      <h3 className="mt-3 break-words text-3xl xl:text-4xl font-extrabold leading-none tracking-tight text-slate-900 dark:text-white">

        {value}

      </h3>

      {/* Divider */}

      {subtitle && (

        <>
          <div className="mt-6 h-px bg-slate-100 dark:bg-slate-800" />

          <p className="mt-5 text-sm leading-6 text-slate-500 dark:text-slate-400">

            {subtitle}

          </p>
        </>

      )}

    </div>
  );
}