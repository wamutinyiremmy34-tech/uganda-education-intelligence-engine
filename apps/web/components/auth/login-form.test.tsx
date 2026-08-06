import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { LoginForm } from "./login-form";
import * as authService from "@/services/auth-service";
import { useUserStore } from "@/store/user-store";

const pushMock = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

// ── Shared mock helpers ─────────────────────────────────────────────────────

const STUB_USER: authService.AuthUser = {
  id: "user-001",
  name: "Test Student",
  email: "student@example.com",
  role: "student",
  is_active: true,
};

const STUB_LOGIN_RESPONSE: authService.LoginResponseData = {
  user: STUB_USER,
  tokens: {
    access_token: "access-token",
    refresh_token: "refresh-token",
    token_type: "bearer",
    expires_in: 1800,
  },
};

describe("LoginForm", () => {
  afterEach(() => {
    pushMock.mockClear();
    vi.restoreAllMocks();
    useUserStore.setState({
      user: null,
      accessToken: null,
      refreshToken: null,
      accessTokenExpiresAt: null,
      isAuthenticated: false,
    });
  });

  it("shows validation errors for an empty submission", async () => {
    render(<LoginForm />);

    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    // Both fields are required; the schema uses min(1) on password.
    expect(await screen.findByText(/email is required/i)).toBeInTheDocument();
    expect(await screen.findByText(/password is required/i)).toBeInTheDocument();
  });

  it("rejects an invalid email", async () => {
    const { container } = render(<LoginForm />);
    const passwordInput = container.querySelector<HTMLInputElement>("#password")!;

    await userEvent.type(screen.getByLabelText(/email/i), "not-an-email");
    await userEvent.type(passwordInput, "password123");
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    expect(await screen.findByText(/valid email/i)).toBeInTheDocument();
  });

  it("logs the user in and redirects to the dashboard on valid submission", async () => {
    vi.spyOn(authService, "apiLogin").mockResolvedValue(STUB_LOGIN_RESPONSE);

    const { container } = render(<LoginForm />);
    const passwordInput = container.querySelector<HTMLInputElement>("#password")!;

    await userEvent.type(screen.getByLabelText(/email/i), "student@example.com");
    await userEvent.type(passwordInput, "password123");
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    await waitFor(() => expect(useUserStore.getState().isAuthenticated).toBe(true));
    expect(useUserStore.getState().user?.email).toBe("student@example.com");
    await waitFor(() => expect(pushMock).toHaveBeenCalledWith("/dashboard"));
  });
});
