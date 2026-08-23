import { Bookmark, LoaderCircle } from "lucide-react";

interface BookmarkButtonProps {
  isSaved: boolean;
  isLoading?: boolean;
  disabled?: boolean;
  showText?: boolean;
  onToggle: () => void;
}

export default function BookmarkButton({
  isSaved,
  isLoading = false,
  disabled = false,
  showText = false,
  onToggle,
}: BookmarkButtonProps) {
  const label = isSaved ? "Remove from Saved" : "Save question";

  return (
    <button
      type="button"
      aria-label={label}
      aria-pressed={isSaved}
      title={label}
      disabled={disabled || isLoading}
      onClick={onToggle}
      className="inline-flex shrink-0 items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-sm font-semibold text-slate-600 transition hover:border-blue-300 hover:text-blue-600 disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-blue-500 dark:hover:text-blue-300"
    >
      {isLoading ? (
        <LoaderCircle className="h-5 w-5 animate-spin" aria-hidden="true" />
      ) : (
        <Bookmark
          className={`h-5 w-5 ${isSaved ? "fill-blue-600 text-blue-600 dark:fill-blue-400 dark:text-blue-400" : ""}`}
          aria-hidden="true"
        />
      )}
      {showText && <span>{label}</span>}
    </button>
  );
}
