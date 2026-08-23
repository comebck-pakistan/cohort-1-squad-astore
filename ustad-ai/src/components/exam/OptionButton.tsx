import { CheckCircle2 } from "lucide-react";

interface OptionButtonProps {
  letter: string;
  text: string;

  selected: boolean;

  onClick: () => void;

  disabled?: boolean;
}

export default function OptionButton({
  letter,
  text,
  selected,
  onClick,
  disabled = false,
}: OptionButtonProps) {
  return (
    <button
      onClick={onClick}
      disabled={disabled}
      className={`group flex w-full items-start gap-5 rounded-2xl border p-5 text-left transition-all duration-300

      ${
        selected
          ? "border-blue-600 bg-blue-50 shadow-md dark:bg-blue-500/10"
          : "border-slate-200 hover:border-blue-300 hover:bg-slate-50 dark:border-slate-700 dark:hover:bg-slate-800"
      }

      ${
        disabled
          ? "cursor-not-allowed opacity-60"
          : "cursor-pointer"
      }`}
    >
      {/* Letter */}

      <div
        className={`flex h-10 w-10 shrink-0 items-center justify-center rounded-xl font-bold transition-all

        ${
          selected
            ? "bg-blue-600 text-white"
            : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300"
        }`}
      >
        {letter}
      </div>

      {/* Option Text */}

      <div className="flex-1">
        <p className="leading-7 text-slate-700 dark:text-slate-200">
          {text}
        </p>
      </div>

      {/* Selected Tick */}

      {selected && (
        <CheckCircle2
          size={22}
          className="shrink-0 text-blue-600"
        />
      )}
    </button>
  );
}