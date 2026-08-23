import { Clock3 } from "lucide-react";

interface Props {
  timeLeft: number;
}

export default function Timer({
  timeLeft,
}: Props) {
  const minutes = Math.floor(timeLeft / 60);
  const seconds = timeLeft % 60;

  const formattedTime = `${String(minutes).padStart(2, "0")}:${String(
    seconds
  ).padStart(2, "0")}`;

  const isWarning = timeLeft <= 300; // Last 5 minutes
  const isCritical = timeLeft <= 60; // Last minute

  return (
    <div
      className={`flex items-center gap-3 rounded-2xl border px-5 py-3 shadow-sm transition-all duration-300

      ${
        isCritical
          ? "border-red-300 bg-red-50 text-red-700 dark:border-red-500/30 dark:bg-red-500/10 dark:text-red-300"
          : isWarning
          ? "border-amber-300 bg-amber-50 text-amber-700 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300"
          : "border-slate-200 bg-white text-slate-900 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
      }`}
    >
      <Clock3
        size={20}
        className={isCritical ? "animate-pulse" : ""}
      />

      <div>
        <p className="text-xs font-medium uppercase tracking-wider opacity-70">
          Time Left
        </p>

        <p className="font-mono text-2xl font-bold tracking-wider">
          {formattedTime}
        </p>
      </div>
    </div>
  );
}