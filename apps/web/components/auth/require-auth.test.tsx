import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { RequireAuth } from "./require-auth";
import { ADMIN_TIER_ROLES, type AuthUser } from "@/services/auth-service";
import { useUserStore } from "@/store/user-store";

const replaceMock = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: replaceMock }),
}));

function authAs(user: AuthUser): void {
  useUserStore.setState({
    user,
    isAuthenticated: true,
    accessToken: "token",
    refreshToken: "refresh",
    accessTokenExpiresAt: Date.now() + 60_000,
  });
}

const SUPER_ADMIN: AuthUser = {
  id: "u-1",
  name: "Super Admin",
  email: "super@example.com",
  role: "super_administrator",
  is_active: true,
};

const ADMIN: AuthUser = {
  id: "u-2",
  name: "Admin",
  email: "admin@example.com",
  role: "administrator",
  is_active: true,
};

const TEACHER: AuthUser = {
  id: "u-3",
  name: "Teacher",
  email: "teacher@example.com",
  role: "teacher",
  is_active: true,
};

describe("RequireAuth", () => {
  // beforeEach, not afterEach: resetting store state *after* a test can run
  // while that test's component is still mounted (React Testing Library's
  // own auto-cleanup afterEach hasn't unmounted it yet), which fires a real
  // redirect effect on the dying component and pollutes replaceMock's call
  // count for the *next* test. Resetting in beforeEach instead guarantees
  // the previous test's component is already unmounted (its own afterEach
  // cleanup completed before this test's beforeEach ever runs).
  beforeEach(() => {
    replaceMock.mockClear();
    useUserStore.setState({
      user: null,
      accessToken: null,
      refreshToken: null,
      accessTokenExpiresAt: null,
      isAuthenticated: false,
    });
  });

  it("redirects to /login when not authenticated", async () => {
    render(
      <RequireAuth>
        <p>secret content</p>
      </RequireAuth>,
    );

    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/login"));
    expect(screen.queryByText("secret content")).not.toBeInTheDocument();
  });

  it("redirects to /dashboard when the role does not match", async () => {
    authAs(TEACHER);

    render(
      <RequireAuth allowedRoles={["super_admin"]}>
        <p>secret content</p>
      </RequireAuth>,
    );

    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/dashboard"));
    expect(screen.queryByText("secret content")).not.toBeInTheDocument();
  });

  it("renders children for a super_administrator gated to super_admin only", async () => {
    authAs(SUPER_ADMIN);

    render(
      <RequireAuth allowedRoles={["super_admin"]}>
        <p>secret content</p>
      </RequireAuth>,
    );

    expect(await screen.findByText("secret content")).toBeInTheDocument();
    expect(replaceMock).not.toHaveBeenCalled();
  });

  it("does not let an administrator (non-super) into a super_admin-only route", async () => {
    authAs(ADMIN);

    render(
      <RequireAuth allowedRoles={["super_admin"]}>
        <p>secret content</p>
      </RequireAuth>,
    );

    await waitFor(() => expect(replaceMock).toHaveBeenCalledWith("/dashboard"));
    expect(screen.queryByText("secret content")).not.toBeInTheDocument();
  });

  it("still lets a super_administrator into an ADMIN_TIER_ROLES-gated route (regression: role model extension must not lock super admins out of existing admin-tier routes)", async () => {
    authAs(SUPER_ADMIN);

    render(
      <RequireAuth allowedRoles={ADMIN_TIER_ROLES}>
        <p>secret content</p>
      </RequireAuth>,
    );

    expect(await screen.findByText("secret content")).toBeInTheDocument();
    expect(replaceMock).not.toHaveBeenCalled();
  });
});
