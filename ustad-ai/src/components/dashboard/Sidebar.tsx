import {
  LayoutDashboard,
  ClipboardCheck,
  Bookmark,
  Bot,
  ChevronRight,
  NotebookPen,
  CalendarDays,
} from "lucide-react";

import { Link, useRouterState } from "@tanstack/react-router";

const navigation = [
  {
    name: "Dashboard",
    icon: LayoutDashboard,
    to: "/dashboard",
  },
  {
    name: "Take a Test",
    icon: ClipboardCheck,
    to: "/mock-tests",
  },
  {
    name: "Saved MCQs",
    icon: Bookmark,
    to: "/saved-mcqs",
  },
  {
    name: "Notes",
    icon: NotebookPen,
    to: "/notes",
  },
  {
    name: "Study Plan",
    icon: CalendarDays,
    to: "/study-plan",
  },
  {
    name: "AI Tutor",
    icon: Bot,
    to: "/chat",
  },
];

export default function Sidebar() {
  const routerState = useRouterState();

  const currentPath = routerState.location.pathname;

  return (
    <aside className="flex h-screen flex-col overflow-y-auto border-r border-slate-200 bg-white/95 backdrop-blur-xl dark:border-slate-800 dark:bg-slate-900/95">
      {/* ---------- Logo ---------- */}

      <div className="border-b border-slate-200 px-6 py-7 dark:border-slate-800">
        <Link to="/dashboard" className="flex items-center gap-4">
          <div className="relative">
            <div className="absolute inset-0 rounded-2xl bg-blue-500/30 blur-xl" />

            <div className="relative flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-blue-600 to-blue-700 shadow-lg">
              <span className="text-lg font-bold text-white">U</span>
            </div>
          </div>

          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-lg font-bold text-slate-900 dark:text-white">Ustad AI</h1>

              <span className="rounded-full bg-blue-100 px-2 py-0.5 text-[10px] font-semibold text-blue-700 dark:bg-blue-500/10 dark:text-blue-300">
                BETA
              </span>
            </div>

            <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">AI-powered MDCAT Prep</p>
          </div>
        </Link>
      </div>

      {/* ---------- Navigation ---------- */}

      <nav className="flex-1 px-4 py-8">
        <p className="mb-5 px-3 text-[11px] font-semibold uppercase tracking-[0.24em] text-slate-400">
          MAIN MENU
        </p>

        <div className="space-y-2">
          {navigation.map((item) => {
            const Icon = item.icon;

            const active = currentPath === item.to || currentPath.startsWith(`${item.to}/`);

            return (
              <Link
                key={item.name}
                to={item.to}
                className={`group flex w-full items-center justify-between rounded-2xl px-4 py-3.5 transition-all duration-300 ${
                  active
                    ? "bg-gradient-to-r from-blue-600 to-blue-700 text-white shadow-lg shadow-blue-500/20"
                    : "text-slate-600 hover:bg-slate-100 hover:translate-x-1 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-white"
                }`}
              >
                <div className="flex items-center gap-4">
                  <Icon size={20} />

                  <span className="font-medium">{item.name}</span>
                </div>

                {active && <ChevronRight size={18} />}
              </Link>
            );
          })}
        </div>
      </nav>
    </aside>
  );
}
