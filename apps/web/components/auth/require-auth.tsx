"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { useHydrated } from "@/hooks/use-hydrated";
import { toFrontendRole } from "@/services/auth-service";
import { useUserStore, type UserRole } from "@/store/user-store";

/**
 * Gates a route behind a real JWT-backed auth session, optionally by role.
 *
 * Performance: Before Zustand hydrates from localStorage we render an instant
 * skeleton that matches the AppShell chrome (sidebar width + header height)
 * so the user sees the correct layout immediately rather than a full-screen
 * spinner.  The skeleton is replaced by the real shell the moment hydration
 * completes — typically <16 ms on a local machine, <50 ms on mobile.
 */
export function RequireAuth({
  children,
  allowedRoles,
}: {
  children: React.ReactNode;
  allowedRoles?: UserRole[];
}) {
  const hydrated = useHydrated();
  const router = useRouter();
  const { isAuthenticated, user } = useUserStore();

  const frontendRole = user ? toFrontendRole(user.role) : null;
  const roleAllowed = !allowedRoles || (frontendRole !== null && allowedRoles.includes(frontendRole));

  React.useEffect(() => {
    if (!hydrated) return;
    if (!isAuthenticated) {
      router.replace("/login");
      return;
    }
    if (!roleAllowed) {
      router.replace("/dashboard");
    }
  }, [hydrated, isAuthenticated, roleAllowed, router]);

  // Pre-hydration: render a layout-matching skeleton so there's no reflow.
  // This is invisible to users on fast devices; on slow devices it shows the
  // correct chrome shape instead of a blank page or a misaligned spinner.
  if (!hydrated || !isAuthenticated || !roleAllowed) {
    return <AppShellSkeleton />;
  }

  return <>{children}</>;
}

/**
 * Structural skeleton that matches AppShell's layout exactly.
 * Uses CSS-only pulse animation — no JS, no extra dependencies.
 */
function AppShellSkeleton() {
  return (
    <div className="flex min-h-screen bg-background" aria-hidden>
      {/* Sidebar skeleton — desktop only */}
      <aside className="hidden w-64 shrink-0 animate-pulse border-r border-sidebar-border bg-sidebar md:flex md:flex-col">
        {/* Logo area */}
        <div className="flex h-14 items-center gap-2 px-4">
          <div className="size-7 rounded-lg bg-muted-foreground/15" />
          <div className="h-4 w-16 rounded bg-muted-foreground/15" />
        </div>
        {/* Nav items */}
        <div className="flex flex-col gap-1 px-2 py-2">
          {[1, 2, 3, 4, 5].map((i) => (
            <div key={i} className="h-9 rounded-xl bg-muted-foreground/10" />
          ))}
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        {/* Header skeleton */}
        <header className="flex h-14 shrink-0 items-center justify-between border-b border-border bg-background/80 px-4 md:px-6">
          <div className="size-8 rounded-lg bg-muted-foreground/10 md:hidden" />
          <div className="hidden md:block" />
          <div className="flex items-center gap-2">
            <div className="size-8 rounded-full bg-muted-foreground/10" />
            <div className="hidden h-4 w-20 rounded bg-muted-foreground/10 sm:block" />
          </div>
        </header>

        {/* Page content area — blank */}
        <main className="flex-1" />
      </div>
    </div>
  );
}
