"use client";

import * as React from "react";
import { useRouter } from "next/navigation";

import { useHydrated } from "@/hooks/use-hydrated";
import { toFrontendRole } from "@/services/auth-service";
import { useUserStore, type UserRole } from "@/store/user-store";

/**
 * Gates a route behind a real JWT-backed auth session, optionally by role.
 *
 * Role check
 * ──────────
 * `user.role` is a `BackendUserRole` (`"student" | "teacher" |
 * "administrator" | "super_administrator"`). `allowedRoles` is expressed
 * in `UserRole` terms (`"student" | "teacher" | "admin"`), so we map
 * through `toFrontendRole` before comparing — both `administrator` and
 * `super_administrator` map to `"admin"`.
 *
 * Redirect behaviour
 * ──────────────────
 * Redirects to `/login` when unauthenticated, or to `/dashboard` when the
 * role is insufficient. Both redirects are deferred until after hydration
 * (see `useHydrated`) so a hard refresh of a protected page doesn't
 * briefly bounce an already-logged-in user.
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

  // Map the raw backend role → frontend role before comparing against
  // the caller's `allowedRoles` list (which is always in frontend terms).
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

  if (!hydrated || !isAuthenticated || !roleAllowed) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="size-8 animate-spin rounded-full border-2 border-primary border-t-transparent" />
      </div>
    );
  }

  return <>{children}</>;
}
