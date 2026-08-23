import {
  ArrowRight,
  BrainCircuit,
  Target,
  TrendingUp,
  Flame,
  PlayCircle,
} from "lucide-react";

import { Link } from "@tanstack/react-router";

const floatingCards = [
  {
    icon: BrainCircuit,
    title: "AI Tutor",
    value: "Explains Every Mistake",
    position: "top-0 left-50",
  },
  {
    icon: Target,
    title: "Today's Goal",
    value: "24 MCQs",
    position: "top-26 left-150",
  },
  {
    icon: Flame,
    title: "14 Day Streak",
    value: "Keep Going",
    position: "top-52 left-50",
  },
  {
    icon: TrendingUp,
    title: "Accuracy",
    value: "82%",
    position: "top-80 left-150",
  },
];

export default function Hero() {
  return (
    <section className="relative overflow-hidden pt-40 pb-32">

      {/* Background */}

      <div className="absolute inset-0 -z-20 bg-[radial-gradient(circle_at_top,rgba(37,99,235,0.10),transparent_65%)]" />

      <div className="absolute inset-0 -z-10 flex justify-center">
        <div className="h-[850px] w-[850px] rounded-full bg-blue-500/10 dark:bg-cyan-500/15 blur-[180px]" />
      </div>

      <div className="mx-auto max-w-7xl px-8">

        {/* Badge */}

        <div className="mb-8 flex justify-center">

          <span className="rounded-full border border-blue-200 bg-blue-50 px-4 py-2 text-sm font-medium text-blue-700 dark:border-blue-500/30 dark:bg-blue-500/10 dark:text-blue-300">

            🇵🇰 Built for MDCAT Students

          </span>

        </div>

        {/* Heading */}

        <div className="mx-auto max-w-5xl text-center">

          <h1 className="text-6xl font-extrabold leading-[1.05] tracking-tight text-slate-900 dark:text-white lg:text-7xl">

            Everything you need
            <br />

            <span className="bg-gradient-to-r from-blue-700 via-blue-600 to-cyan-500 bg-clip-text text-transparent">

              to crack MDCAT.

            </span>

          </h1>

          <p className="mx-auto mt-8 max-w-3xl text-xl leading-9 text-slate-600 dark:text-slate-400">

            Master every chapter with adaptive practice,
            an AI tutor, personalized revision,
            and performance analytics designed specifically
            for MDCAT students.

          </p>

        </div>

        {/* Buttons */}

        <div className="mt-12 flex flex-wrap justify-center gap-5">

          <Link
            to="/auth"
            className="flex items-center gap-2 rounded-full bg-blue-600 px-8 py-4 font-semibold text-white shadow-lg transition-all duration-300 hover:-translate-y-1 hover:bg-blue-700 hover:shadow-xl"
          >
            Start Preparing
            <ArrowRight size={18} />
          </Link>

          <a
            href="#workflow"
            className="flex items-center gap-2 rounded-full border border-slate-300 bg-white px-8 py-4 font-semibold text-slate-800 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-blue-600 hover:text-blue-600 hover:shadow-md dark:border-slate-800 dark:bg-slate-800 dark:text-white"
          >
            <PlayCircle size={18} />
            See How It Works
          </a>

        </div>

        {/* Trust Row */}

        <div className="mt-10 flex flex-wrap justify-center gap-8 text-sm text-slate-500 dark:text-slate-400">

          <span>✓ AI Tutor</span>

          <span>✓ Personalized Study Plans</span>

          <span>✓ Mock Tests</span>

          <span>✓ Performance Analytics</span>

        </div>

        {/* Floating Cards */}

        <div className="relative mx-auto mt-28 h-[360px] max-w-5xl">

          {floatingCards.map((card) => {

            const Icon = card.icon;

            return (

              <div
                key={card.title}
                className={`absolute ${card.position} hidden lg:block animate-[float_6s_ease-in-out_infinite]`}
              >

                <div className="w-64 rounded-3xl border border-slate-200 bg-white/80 dark:bg-slate-900/60 dark:backdrop-blur-2xl  p-5 shadow-lg backdrop-blur-xl transition-all duration-300 hover:-translate-y-2 hover:shadow-2xl dark:border-slate-700 dark:bg-slate-900/80">

                  <div className="mb-4 flex h-10 w-10 items-center justify-center rounded-2xl bg-blue-100 text-blue-600 dark:bg-blue-500/10">

                    <Icon size={20} />

                  </div>

                  <p className="text-sm font-semibold text-slate-900 dark:text-white">

                    {card.title}

                  </p>

                  <p className="mt-2 text-lg font-bold text-slate-700 dark:text-slate-200">

                    {card.value}

                  </p>

                </div>

              </div>

            );

          })}

        </div>

      </div>

    </section>
  );
}