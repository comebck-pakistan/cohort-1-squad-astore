import type { Session } from "@supabase/supabase-js";
import { ChevronDown, LogOut } from "lucide-react";

import ThemeToggle from "@/components/landing/ThemeToggle";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { supabase } from "@/integrations/supabase/client";

interface TopbarProps {
  session: Session;
}

export default function Topbar({ session }: TopbarProps) {
  const { user } = session;
  const metadata = user.user_metadata;
  const email = user.email ?? "";
  const name = metadata.display_name || metadata.full_name || metadata.name || email || "User";
  const avatarUrl = metadata.avatar_url || metadata.picture;
  const initial = name.trim().charAt(0).toUpperCase() || "U";

  async function handleLogout() {
    await supabase.auth.signOut();
    window.location.href = "/auth";
  }

  return (
    <header className="flex h-20 items-center justify-end gap-4 px-8">
      <ThemeToggle />

      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <button className="flex items-center gap-3 rounded-2xl border border-slate-200 bg-white px-3 py-2 transition-all duration-300 hover:-translate-y-0.5 hover:shadow-md dark:border-slate-700 dark:bg-slate-900">
            <div className="relative flex h-10 w-10 items-center justify-center overflow-hidden rounded-xl bg-gradient-to-br from-blue-600 to-blue-700 font-bold text-white shadow-lg">
              <span>{initial}</span>
              {typeof avatarUrl === "string" && avatarUrl && (
                <img
                  src={avatarUrl}
                  alt=""
                  referrerPolicy="no-referrer"
                  className="absolute inset-0 h-full w-full object-cover"
                  onError={(event) => {
                    event.currentTarget.style.display = "none";
                  }}
                />
              )}
            </div>

            <div className="hidden min-w-0 text-left sm:block">
              <p className="max-w-40 truncate text-sm font-semibold">{name}</p>
            </div>

            <ChevronDown size={16} className="text-slate-400" />
          </button>
        </DropdownMenuTrigger>

        <DropdownMenuContent
          align="end"
          sideOffset={8}
          className="w-64 rounded-2xl border-slate-200 p-2 shadow-xl dark:border-slate-700"
        >
          <DropdownMenuLabel className="px-3 py-2 font-normal">
            <p className="truncate text-sm font-semibold text-slate-900 dark:text-white">{name}</p>
            {email && (
              <p className="mt-1 truncate text-xs text-slate-500 dark:text-slate-400">{email}</p>
            )}
          </DropdownMenuLabel>

          <DropdownMenuSeparator />

          <DropdownMenuItem
            onSelect={handleLogout}
            className="cursor-pointer rounded-xl px-3 py-2.5 text-slate-600 focus:bg-red-50 focus:text-red-600 dark:text-slate-300 dark:focus:bg-red-500/10 dark:focus:text-red-400"
          >
            <LogOut size={18} />
            Sign out
          </DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </header>
  );
}
