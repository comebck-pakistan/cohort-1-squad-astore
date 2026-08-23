import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { getDashboard, getInsights, type Insights } from "@/lib/api";

import SectionHeader from "@/components/dashboard/SectionHeader";
import StatsGrid from "@/components/dashboard/StatsGrid";
import RecentMockTestsTable from "@/components/dashboard/RecentMockTestsTable";
import WeakTopicsCard from "@/components/dashboard/WeakTopicsCard";

export const Route = createFileRoute("/_authenticated/dashboard")({
  head: () => ({
    meta: [
      {
        title: "Dashboard • Ustad AI",
      },
    ],
  }),
  component: Dashboard,
});

interface Attempt {
  id: number;
  subject?: string;
  score: number;
  total_questions: number;
  submitted_at?: string;
}

interface DashboardData {
  tests_taken: number;
  average_score: number;
  recent_attempts: Attempt[];

  study_streak?: number;
  today_goal?: number;

  weakest_topics?: {
    topic: string;
    accuracy: number;
  }[];
}

function Dashboard() {
  const [dashboard, setDashboard] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [insights, setInsights] = useState<Insights | null>(null);
  const [insightsLoading, setInsightsLoading] = useState(true);
  const [insightsError, setInsightsError] = useState(false);

  useEffect(() => {
    async function loadDashboard() {
      try {
        const data = await getDashboard();
        setDashboard(data);
      } catch (err) {
        console.error(err);
      } finally {
        setLoading(false);
      }
    }

    loadDashboard();
    getInsights()
      .then(setInsights)
      .catch(() => setInsightsError(true))
      .finally(() => setInsightsLoading(false));
  }, []);

  return (
    <main className="mx-auto w-full max-w-[1600px] space-y-10 px-8 py-10">
      {loading ? (
        <p className="text-slate-500 dark:text-slate-400">Loading your dashboard...</p>
      ) : !dashboard ? (
        <p className="text-red-500">Failed to load dashboard.</p>
      ) : (
        <>
          <SectionHeader
            title="Dashboard"
            description="Welcome back. Here's how your preparation is going."
          />

          <StatsGrid
            testsTaken={dashboard.tests_taken}
            averageScore={dashboard.average_score}
            studyStreak={dashboard.study_streak}
            todayGoal={dashboard.today_goal}
          />

          <section className="space-y-8">
            <RecentMockTestsTable attempts={dashboard.recent_attempts ?? []} />

            <WeakTopicsCard
              topics={insights?.weak_topics}
              loading={insightsLoading}
              error={insightsError}
            />
          </section>
        </>
      )}
    </main>
  );
}
