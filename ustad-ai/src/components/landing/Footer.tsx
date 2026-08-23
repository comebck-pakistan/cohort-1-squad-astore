import { Linkedin, Mail, Instagram } from "lucide-react";

export default function Footer() {
  return (
    <footer className="border-t border-slate-200 bg-white dark:border-slate-800 dark:bg-[#0B1220]">

      <div className="mx-auto flex max-w-7xl flex-col gap-10 px-8 py-20 lg:flex-row lg:items-center lg:justify-between">

        {/* Left */}

        <div>

          <div className="flex items-center gap-3">


            <div className="h-3 w-3 rounded-full bg-blue-600" />

            <span className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">
              Ustad AI
            </span>

            <span className="rounded-full bg-slate-100 px-2 py-1 text-xs font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-400">
              Beta
            </span>

          </div>

          <p className="mt-5 max-w-md text-[15px] leading-7 text-slate-600 dark:text-slate-400">
            AI-powered preparation built for students who want to study
            smarter—not longer.
          </p>

        </div>

        {/* Right */}

        <div className="flex flex-col items-start gap-8 lg:items-end">

          <div className="flex items-center gap-8 text-[15px] font-medium">

            <a
              href="#workflow"
              className="transition hover:text-blue-600"
            >
              Features
            </a>

            <a
              href="#workflow"
              className="transition hover:text-blue-600"
            >
              How it works
            </a>

            <span aria-disabled="true">Contact</span>

          </div>

          <div className="flex items-center gap-5">

            <span
              aria-label="Instagram (coming soon)"
              className="rounded-2xl border border-slate-200 p-3.5 dark:border-slate-700"
            >
              <Instagram size={18} />
            </span>

            <span
              aria-label="LinkedIn (coming soon)"
              className="rounded-2xl border border-slate-200 p-3.5 dark:border-slate-700"
            >
              <Linkedin size={18} />
            </span>

            <span
              aria-label="Email (coming soon)"
              className="rounded-2xl border border-slate-200 p-3.5 dark:border-slate-700"
            >
              <Mail size={18} />
            </span>

          </div>

        </div>

      </div>

      <div className="border-t border-slate-200 dark:border-slate-800">

        <div className="mx-auto flex max-w-7xl flex-col gap-3 px-8 py-6 text-sm text-slate-500 lg:flex-row lg:items-center lg:justify-between">

          <span>
            © 2026 Ustad AI. All rights reserved.
          </span>

          <span>
            Built with ❤️ in Pakistan.
          </span>

        </div>

      </div>

    </footer>
  );
}
