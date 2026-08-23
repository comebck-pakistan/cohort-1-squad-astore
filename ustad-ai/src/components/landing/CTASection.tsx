import { ArrowRight } from "lucide-react";
import { Link } from "@tanstack/react-router";

export default function CTASection() {
  return (
    <section className="py-32">
      <div className="mx-auto max-w-7xl px-8">

        <div className="relative overflow-hidden rounded-[40px] border border-slate-200 bg-gradient-to-br from-blue-600 via-blue-700 to-slate-900 px-12 py-24 text-center shadow-2xl">

          {/* Glow */}
          <div className="absolute inset-0 flex justify-center">
            <div className="h-[500px] w-[500px] rounded-full bg-white/10 blur-[180px]" />
          </div>


          <div className="relative z-10">

            <span className="rounded-full border border-white/20 bg-white/10 px-4 py-2 text-sm text-white/90 backdrop-blur">
              Built for students aiming higher
            </span>

            <h2 className="mx-auto mt-8 max-w-3xl text-5xl font-extrabold leading-tight text-white lg:text-6xl">
              Prepare with confidence.
              <br />
              Walk into MDCAT ready.
            </h2>

            <p className="mx-auto mt-8 max-w-2xl text-lg leading-8 text-blue-100">
              Practice smarter with AI-powered guidance, personalized feedback, and a study system designed specifically for MDCAT.
            </p>

            <div className="mt-12 flex flex-wrap justify-center gap-5">

              <Link
                to="/auth"
                className="flex items-center gap-2 rounded-2xl bg-white px-8 py-4 font-semibold text-slate-900 transition-all duration-300 hover:-translate-y-0.5 hover:scale-[1.02] hover:shadow-xl"
              >
                Start Preparing Free
                <ArrowRight size={18} />
              </Link>

              <a
                href="#workflow"
                className="rounded-2xl border border-white/30 px-8 py-4 font-semibold text-white transition-all duration-300 hover:bg-white/10"
              >
                Explore Features
              </a>

            </div>

          </div>

        </div>

      </div>
    </section>
  );
}