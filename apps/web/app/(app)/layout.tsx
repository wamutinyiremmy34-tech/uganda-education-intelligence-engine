"use client";

import { RequireAuth } from "@/components/auth/require-auth";
import { AppShell } from "@/components/layout/app-shell";

/**
 * Shared shell for every authenticated route (dashboard, tutor, cbt,
 * knowledge, admin, settings).
 *
 * Layouts persist across client-side navigations within the same route
 * group — unlike a page-level wrapper, which fully unmounts and remounts
 * on every navigation. Keeping RequireAuth + AppShell here means the
 * sidebar/header stay mounted and the auth-hydration check runs once per
 * session instead of flashing a spinner on every single page change.
 */
export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireAuth>
      <AppShell>{children}</AppShell>
    </RequireAuth>
  );
}
