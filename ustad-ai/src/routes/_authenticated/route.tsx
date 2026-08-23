import {
  createFileRoute,
  Outlet,
  redirect,
  useRouterState,
} from "@tanstack/react-router";

import { supabase } from "@/integrations/supabase/client";

import AppShell from "@/components/dashboard/AppShell";

export const Route = createFileRoute("/_authenticated")({
  ssr: false,

  beforeLoad: async () => {
    const {
      data: { session },
    } = await supabase.auth.getSession();

    if (!session) {
      throw redirect({
        to: "/auth",
      });
    }

    return {
      session,
    };
  },

  component: AuthLayout,
});

function AuthLayout() {
  const { session } = Route.useRouteContext();
  const isTestTakingPage = useRouterState({
    select: (state) =>
      state.matches.some(
        (match) => match.routeId === "/_authenticated/mock-tests/$id",
      ),
  });

  if (isTestTakingPage) {
    return <Outlet />;
  }

  return (
    <AppShell session={session}>
      <Outlet />
    </AppShell>
  );
}
