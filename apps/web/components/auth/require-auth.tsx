"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { useHydrated } from "@/hooks/use-hydrated";
import { useUserStore, type UserRole } from "@/store/user-store";

/**
 * Gates a page behind the mocked auth session, optionally by role.
 * Redirects to `/login` (unauthenticated) or `/dashboard` (wrong role)
 * once client-side hydration has settled — see `useHydrated`'s docstring
 * for why the check can't run on the very first render.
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

  const roleAllowed = !allowedRoles || (user && allowedRoles.includes(user.role));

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

  if (!hydrated || !isAuthenticated || !roleAllowed) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="size-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      </div>
    );
  }

  return <>{children}</>;
}
