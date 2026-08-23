interface SectionHeaderProps {
  badge?: string;
  title: string;
  description?: string;
  action?: React.ReactNode;
}

export default function SectionHeader({
  badge,
  title,
  description,
  action,
}: SectionHeaderProps) {
  return (
    <div className="mb-12 flex flex-col gap-8 lg:flex-row lg:items-end lg:justify-between">

      {/* Left */}

      <div className="max-w-3xl">

        {badge && (
          <span className="rounded-full border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 dark:border-blue-500/20 dark:bg-blue-500/10 dark:text-blue-300">
            {badge}
          </span>
        )}

        <h1 className="mt-6 text-5xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          {title}
        </h1>

        {description && (
          <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-600 dark:text-slate-400">
            {description}
          </p>
        )}

      </div>

      {/* Right */}

      {action && (
        <div className="shrink-0">
          {action}
        </div>
      )}

    </div>
  );
}