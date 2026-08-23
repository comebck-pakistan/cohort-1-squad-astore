import { Link } from "@tanstack/react-router";
import { Menu, X } from "lucide-react";
import { useEffect, useState } from "react";

import ThemeToggle from "./ThemeToggle";

export default function Navbar() {
  const [scrolled, setScrolled] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const handleScroll = () => {
      setScrolled(window.scrollY > 30);
    };

    window.addEventListener("scroll", handleScroll);

    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  function closeMobileMenu() {
    setMobileOpen(false);
  }

  return (
    <header
      className={`fixed left-0 right-0 top-0 z-50 transition-all duration-300 ${
        scrolled || mobileOpen
          ? "border-b border-slate-200 bg-white/80 shadow-[0_8px_30px_rgba(15,23,42,0.06)] backdrop-blur-2xl dark:border-slate-700 dark:bg-[#0B1220]/85"
          : "bg-transparent"
      }`}
    >
      <div className="mx-auto flex h-20 items-center justify-between px-6 lg:px-10">

        {/* Logo */}

        <Link
          to="/"
          onClick={closeMobileMenu}
          className="flex items-center gap-3 font-bold tracking-tight"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 font-bold text-white shadow-lg">
            U
          </div>

          <span className="text-[22px]">Ustad AI</span>

          <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-1 text-[11px] font-medium text-blue-700 dark:border-blue-500/30 dark:bg-blue-500/10 dark:text-blue-300">
            Beta
          </span>
        </Link>

        {/* Desktop Navigation */}

        <nav className="hidden items-center gap-8 text-[15px] font-medium md:flex">
          <a
            href="#workflow"
            className="transition-all duration-300 hover:-translate-y-0.5 hover:text-blue-600"
          >
            Features
          </a>

          <a
            href="#workflow"
            className="transition-all duration-300 hover:-translate-y-0.5 hover:text-blue-600"
          >
            Workflow
          </a>

          <a
            href="#dashboard"
            className="transition-all duration-300 hover:-translate-y-0.5 hover:text-blue-600"
          >
            Dashboard
          </a>
        </nav>

        {/* Desktop Right */}

        <div className="hidden items-center gap-4 md:flex">
          <ThemeToggle />

          <Link
            to="/auth"
            className="text-[15px] font-medium text-slate-600 transition-colors hover:text-slate-900 dark:text-slate-300 dark:hover:text-white"
          >
            Log in
          </Link>

          <Link
            to="/auth"
            className="rounded-full bg-blue-600 px-6 py-3.5 text-sm font-semibold text-white transition-all duration-300 hover:-translate-y-0.5 hover:bg-blue-700 hover:shadow-lg"
          >
            Start Preparing →
          </Link>
        </div>

        {/* Mobile Menu Button */}

        <button
          type="button"
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((open) => !open)}
          className="flex h-10 w-10 items-center justify-center rounded-xl border border-slate-200 bg-white/70 text-slate-700 transition hover:border-blue-300 hover:text-blue-600 dark:border-slate-700 dark:bg-slate-900/70 dark:text-slate-200 md:hidden"
        >
          {mobileOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>

      {/* Mobile Navigation */}

      {mobileOpen && (
        <div className="border-t border-slate-200 bg-white/95 px-6 py-6 backdrop-blur-2xl dark:border-slate-700 dark:bg-[#0B1220]/95 md:hidden">
          <nav className="flex flex-col gap-2">

            <a
              href="#workflow"
              onClick={closeMobileMenu}
              className="rounded-xl px-4 py-3 text-sm font-medium transition-colors hover:bg-slate-100 hover:text-blue-600 dark:hover:bg-slate-800"
            >
              Features
            </a>

            <a
              href="#workflow"
              onClick={closeMobileMenu}
              className="rounded-xl px-4 py-3 text-sm font-medium transition-colors hover:bg-slate-100 hover:text-blue-600 dark:hover:bg-slate-800"
            >
              Workflow
            </a>

            <a
              href="#dashboard"
              onClick={closeMobileMenu}
              className="rounded-xl px-4 py-3 text-sm font-medium transition-colors hover:bg-slate-100 hover:text-blue-600 dark:hover:bg-slate-800"
            >
              Dashboard
            </a>

            <div className="my-3 h-px bg-slate-200 dark:bg-slate-700" />

            <div className="flex items-center justify-between px-4 py-2">
              <span className="text-sm font-medium text-slate-600 dark:text-slate-300">
                Appearance
              </span>

              <ThemeToggle />
            </div>

            <Link
              to="/auth"
              onClick={closeMobileMenu}
              className="mt-2 rounded-xl px-4 py-3 text-sm font-medium text-slate-600 transition-colors hover:bg-slate-100 hover:text-slate-900 dark:text-slate-300 dark:hover:bg-slate-800 dark:hover:text-white"
            >
              Log in
            </Link>

            <Link
              to="/auth"
              onClick={closeMobileMenu}
              className="mt-1 rounded-xl bg-blue-600 px-4 py-3 text-center text-sm font-semibold text-white transition-all hover:bg-blue-700"
            >
              Start Preparing →
            </Link>

          </nav>
        </div>
      )}
    </header>
  );
}