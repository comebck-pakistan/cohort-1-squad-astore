import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { ArrowRight, CheckCircle2, Eye, EyeOff, ShieldCheck } from "lucide-react";

import { supabase } from "@/integrations/supabase/client";

export const Route = createFileRoute("/auth")({
  head: () => ({
    meta: [
      { title: "Sign in — Ustad AI" },
      {
        name: "description",
        content:
          "Log in or create your Ustad AI account to start preparing.",
      },
    ],
  }),
  component: AuthPage,
});

function AuthPage() {
  const nav = useNavigate();

  const [mode, setMode] = useState<
    "login" | "signup" | "forgot" | "reset"
  >("login");

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [name, setName] = useState("");

  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    const hashParams = new URLSearchParams(window.location.hash.slice(1));
    const queryParams = new URLSearchParams(window.location.search);
    const isRecoveryCallback =
      hashParams.get("type") === "recovery" ||
      queryParams.get("type") === "recovery";
    const callbackError =
      hashParams.get("error_description") ||
      queryParams.get("error_description");

    if (callbackError) {
      setErr(
        `${callbackError.replace(/\+/g, " ")} Please request a new password reset link.`,
      );
    } else if (isRecoveryCallback) {
      setMode("reset");
    }

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (event === "PASSWORD_RECOVERY") {
        setErr(null);
        setMode("reset");
        return;
      }

      if (event === "INITIAL_SESSION" && session && !isRecoveryCallback) {
        nav({ to: "/dashboard" });
      }
    });

    return () => subscription.unsubscribe();
  }, [nav]);

  function switchMode() {
    setErr(null);
    setNotice(null);
    setMode((current) => (current === "login" ? "signup" : "login"));
  }

  async function requestPasswordReset() {
    setErr(null);
    setNotice(null);
    setBusy(true);

    try {
      const { error } = await supabase.auth.resetPasswordForEmail(email, {
        redirectTo: `${window.location.origin}/auth`,
      });

      if (error) throw error;

      setNotice("Check your email for a password reset link.");
    } catch (e: any) {
      setErr(e.message ?? "Unable to send the password reset email.");
    } finally {
      setBusy(false);
    }
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();

    setErr(null);
    setBusy(true);

    try {
      if (mode === "forgot") {
        await requestPasswordReset();
        return;
      }

      if (mode === "reset") {
        if (password !== confirmPassword) {
          throw new Error("Passwords do not match.");
        }

        const { data } = await supabase.auth.getSession();
        if (!data.session) {
          throw new Error(
            "This password reset link is invalid or has expired. Please request a new one.",
          );
        }

        const { error } = await supabase.auth.updateUser({ password });
        if (error) throw error;

        await supabase.auth.signOut();
        setPassword("");
        setConfirmPassword("");
        setMode("login");
        setNotice("Password updated. You can now log in with your new password.");
        return;
      }

      if (mode === "signup") {
        const { data, error } = await supabase.auth.signUp({
          email,
          password,
          options: {
            emailRedirectTo: `${window.location.origin}/auth`,
            data: {
              display_name: name || email.split("@")[0],
            },
          },
        });

        if (error) throw error;

        if (!data.session) {
          setErr(
            "Account created. Please check your email to confirm your account.",
          );
          return;
        }

        nav({ to: "/dashboard" });
      } else {
        const { data, error } = await supabase.auth.signInWithPassword({
          email,
          password,
        });

        if (error) throw error;

        if (!data.session) {
          throw new Error("Login succeeded but no session was created.");
        }

        nav({ to: "/dashboard" });
      }
    } catch (e: any) {
      setErr(e.message ?? "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  async function google() {
    setErr(null);
    setBusy(true);

    const { error } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: {
        redirectTo: `${window.location.origin}/auth`,
      },
    });

    if (error) {
      setErr(error.message);
      setBusy(false);
    }
  }

  return (
    <div className="relative min-h-screen overflow-hidden bg-slate-50 text-slate-900 dark:bg-[#080F1C] dark:text-white">

      {/* Background glow */}
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -left-40 -top-40 h-[500px] w-[500px] rounded-full bg-blue-500/10 blur-[120px] dark:bg-blue-500/10" />
        <div className="absolute -bottom-40 -right-40 h-[500px] w-[500px] rounded-full bg-indigo-500/10 blur-[120px] dark:bg-indigo-500/10" />
      </div>

      {/* Top branding */}
      <div className="relative z-10 flex justify-center px-6 pt-8 sm:justify-start sm:px-10">
        <Link
          to="/"
          className="group flex items-center gap-3"
        >
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-600 text-sm font-bold text-white shadow-lg shadow-blue-600/20 transition-transform duration-300 group-hover:-translate-y-0.5">
            U
          </div>

          <div className="flex items-center gap-2">
            <span className="text-xl font-bold tracking-tight">
              Ustad AI
            </span>

            <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-0.5 text-[10px] font-semibold text-blue-700 dark:border-blue-500/20 dark:bg-blue-500/10 dark:text-blue-300">
              BETA
            </span>
          </div>
        </Link>
      </div>

      {/* Main */}
      <main className="relative z-10 flex min-h-[calc(100vh-88px)] items-center justify-center px-5 py-12">

        <div className="grid w-full max-w-5xl items-center gap-16 lg:grid-cols-[1fr_430px]">

          {/* Left content */}
          <div className="hidden lg:block">

            <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-blue-200 bg-white/70 px-4 py-2 text-sm font-medium text-blue-700 shadow-sm backdrop-blur dark:border-blue-500/20 dark:bg-white/5 dark:text-blue-300">
              <ShieldCheck size={16} />
              Your preparation, your progress
            </div>

            <h1 className="max-w-xl text-5xl font-extrabold leading-[1.08] tracking-[-0.04em] text-slate-950 dark:text-white">
              Prepare smarter.
              <br />
              <span className="text-blue-600">
                Go into MDCAT ready.
              </span>
            </h1>

            <p className="mt-7 max-w-lg text-lg leading-8 text-slate-600 dark:text-slate-400">
              Your personalized preparation space for practicing MCQs,
              tracking progress, and getting AI-powered guidance.
            </p>

            <div className="mt-9 space-y-4">

              {[
                "Practice with syllabus-focused questions",
                "Track your preparation and performance",
                "Get guidance when you get stuck",
              ].map((item) => (
                <div
                  key={item}
                  className="flex items-center gap-3 text-sm font-medium text-slate-700 dark:text-slate-300"
                >
                  <CheckCircle2
                    size={19}
                    className="shrink-0 text-blue-600"
                  />
                  {item}
                </div>
              ))}

            </div>
          </div>

          {/* Auth card */}
          <div className="w-full">

            <div className="rounded-[32px] border border-slate-200 bg-white/90 p-7 shadow-[0_25px_80px_rgba(15,23,42,0.10)] backdrop-blur-xl sm:p-9 dark:border-slate-800 dark:bg-slate-900/90 dark:shadow-black/20">

              {/* Header */}
              <div className="mb-8">

                <h2 className="text-3xl font-bold tracking-[-0.03em]">
                  {mode === "login"
                    ? "Welcome back"
                    : mode === "signup"
                      ? "Create your account"
                      : mode === "forgot"
                        ? "Reset your password"
                        : "Choose a new password"}
                </h2>

                <p className="mt-2 text-sm leading-6 text-slate-500 dark:text-slate-400">
                  {mode === "login"
                    ? "Continue where you left off."
                    : mode === "signup"
                      ? "Start your preparation journey with Ustad AI."
                      : mode === "forgot"
                        ? "We'll email you a secure password reset link."
                        : "Enter a new password for your account."}
                </p>

              </div>

              {/* Google */}
              {(mode === "login" || mode === "signup") && (
                <>
                  <button
                    type="button"
                    onClick={google}
                    disabled={busy}
                    className="flex w-full items-center justify-center gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-3.5 text-sm font-semibold text-slate-700 transition-all duration-300 hover:-translate-y-0.5 hover:border-slate-300 hover:shadow-md disabled:cursor-not-allowed disabled:opacity-60 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:border-slate-600"
                  >
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-white text-sm font-bold">
                      G
                    </span>

                    Continue with Google
                  </button>

                  {/* Divider */}
                  <div className="my-7 flex items-center gap-4">
                    <div className="h-px flex-1 bg-slate-200 dark:bg-slate-800" />

                    <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                      or continue with email
                    </span>

                    <div className="h-px flex-1 bg-slate-200 dark:bg-slate-800" />
                  </div>
                </>
              )}

              {/* Form */}
              <form onSubmit={submit} className="space-y-5">

                {mode === "signup" && (
                  <div>
                    <label
                      htmlFor="name"
                      className="mb-2 block text-sm font-semibold"
                    >
                      Your name
                    </label>

                    <input
                      id="name"
                      type="text"
                      value={name}
                      onChange={(e) => setName(e.target.value)}
                      placeholder="Umair Akram"
                      className="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm outline-none transition-all placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-800/70 dark:placeholder:text-slate-500 dark:focus:bg-slate-800"
                    />
                  </div>
                )}

                {mode !== "reset" && <div>
                  <label
                    htmlFor="email"
                    className="mb-2 block text-sm font-semibold"
                  >
                    Email address
                  </label>

                  <input
                    id="email"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm outline-none transition-all placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-800/70 dark:placeholder:text-slate-500 dark:focus:bg-slate-800"
                  />
                </div>}

                {mode !== "forgot" && <div>
                  <div className="mb-2 flex items-center justify-between">
                    <label
                      htmlFor="password"
                      className="text-sm font-semibold"
                    >
                      Password
                    </label>

                    {mode === "login" && (
                      <button
                        type="button"
                        onClick={() => {
                          setErr(null);
                          setNotice(null);
                          setMode("forgot");
                        }}
                        className="text-xs font-medium text-blue-600 transition hover:text-blue-700 dark:text-blue-400"
                      >
                        Forgot password?
                      </button>
                    )}
                  </div>

                  <div className="relative">
                    <input
                      id="password"
                      type={showPassword ? "text" : "password"}
                      required
                      minLength={6}
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      placeholder="••••••••"
                      className="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 pr-12 text-sm outline-none transition-all placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-800/70 dark:placeholder:text-slate-500 dark:focus:bg-slate-800"
                    />

                    <button
                      type="button"
                      onClick={() => setShowPassword((value) => !value)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 rounded-lg p-2 text-slate-400 transition hover:text-slate-700 dark:hover:text-slate-200"
                    >
                      {showPassword ? (
                        <EyeOff size={18} />
                      ) : (
                        <Eye size={18} />
                      )}
                    </button>
                  </div>
                </div>}

                {mode === "reset" && (
                  <div>
                    <label
                      htmlFor="confirm-password"
                      className="mb-2 block text-sm font-semibold"
                    >
                      Confirm new password
                    </label>

                    <input
                      id="confirm-password"
                      type={showPassword ? "text" : "password"}
                      required
                      minLength={6}
                      value={confirmPassword}
                      onChange={(e) => setConfirmPassword(e.target.value)}
                      className="h-12 w-full rounded-2xl border border-slate-200 bg-slate-50 px-4 text-sm outline-none transition-all placeholder:text-slate-400 focus:border-blue-500 focus:bg-white focus:ring-4 focus:ring-blue-500/10 dark:border-slate-700 dark:bg-slate-800/70 dark:placeholder:text-slate-500 dark:focus:bg-slate-800"
                    />
                  </div>
                )}

                {notice && (
                  <div className="rounded-2xl border border-green-200 bg-green-50 px-4 py-3 text-sm leading-6 text-green-700 dark:border-green-500/20 dark:bg-green-500/10 dark:text-green-400">
                    {notice}
                  </div>
                )}

                {err && (
                  <div className="rounded-2xl border border-red-200 bg-red-50 px-4 py-3 text-sm leading-6 text-red-600 dark:border-red-500/20 dark:bg-red-500/10 dark:text-red-400">
                    {err}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={busy}
                  className="group flex h-12 w-full items-center justify-center gap-2 rounded-2xl bg-blue-600 px-5 text-sm font-semibold text-white shadow-lg shadow-blue-600/20 transition-all duration-300 hover:-translate-y-0.5 hover:bg-blue-700 hover:shadow-xl disabled:cursor-not-allowed disabled:opacity-60 disabled:hover:translate-y-0"
                >
                  {busy
                    ? "Please wait..."
                    : mode === "login"
                      ? "Log in"
                      : mode === "signup"
                        ? "Create account"
                        : mode === "forgot"
                          ? "Send reset link"
                          : "Save new password"}

                  {!busy && (
                    <ArrowRight
                      size={17}
                      className="transition-transform duration-300 group-hover:translate-x-1"
                    />
                  )}
                </button>

              </form>

              {/* Switch mode */}
              {mode !== "reset" && <div className="mt-7 border-t border-slate-100 pt-6 text-center dark:border-slate-800">

                <span className="text-sm text-slate-500 dark:text-slate-400">
                  {mode === "forgot"
                    ? "Remembered your password?"
                    : mode === "login"
                    ? "Don't have an account?"
                    : "Already have an account?"}
                </span>

                <button
                  type="button"
                  onClick={() => {
                    if (mode === "forgot") {
                      setErr(null);
                      setNotice(null);
                      setMode("login");
                    } else {
                      switchMode();
                    }
                  }}
                  className="ml-1.5 text-sm font-semibold text-blue-600 transition hover:text-blue-700 dark:text-blue-400"
                >
                  {mode === "forgot"
                    ? "Log in"
                    : mode === "login"
                    ? "Create one"
                    : "Log in"}
                </button>

              </div>}

            </div>

            <p className="mt-6 text-center text-xs leading-5 text-slate-400">
              By continuing, you agree to use Ustad AI responsibly as a
              preparation tool.
            </p>

          </div>

        </div>
      </main>
    </div>
  );
}
