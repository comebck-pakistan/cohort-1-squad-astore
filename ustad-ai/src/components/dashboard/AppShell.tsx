import type { ReactNode } from "react";
import type { Session } from "@supabase/supabase-js";
import Sidebar from "./Sidebar";
import Topbar from "./Topbar";

interface AppShellProps {
  children: ReactNode;
  session: Session;
}

export default function AppShell({ children, session }: AppShellProps) {
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950">

      <aside className="fixed inset-y-0 left-0 z-40 hidden w-72 overflow-y-auto border-r border-slate-200 bg-white dark:border-slate-800 dark:bg-slate-900 lg:block">
        <Sidebar />
      </aside>

      <div className="lg:pl-72">

        <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/80 backdrop-blur-xl dark:border-slate-800 dark:bg-slate-950/80">
          <Topbar session={session} />
        </header>

        <main className="min-h-screen">
          <div className="mx-auto max-w-[1600px] px-8 py-10">
            {children}
          </div>
        </main>

      </div>

    </div>
  );
}
