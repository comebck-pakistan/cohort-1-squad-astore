import { Moon, Sun } from "lucide-react";
import { useTheme } from "@/context/ThemeContext";

export default function ThemeToggle() {
  const { theme, toggleTheme } = useTheme();

  const dark = theme === "dark";

  return (
    <button
      onClick={toggleTheme}
      aria-label="Toggle Theme"
      className="
      flex h-11 w-11 items-center justify-center
      rounded-2xl
      border border-slate-200
      bg-white
      transition-all duration-300
      hover:-translate-y-0.5
      hover:shadow-lg
      dark:border-slate-700
      dark:bg-slate-900
      "
    >
      {dark ? <Sun size={18} /> : <Moon size={18} />}
    </button>
  );
}