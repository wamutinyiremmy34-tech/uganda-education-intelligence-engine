import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";

import { LoginForm } from "./login-form";
import { useUserStore } from "@/store/user-store";

const pushMock = vi.fn();
vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

describe("LoginForm", () => {
  afterEach(() => {
    pushMock.mockClear();
    useUserStore.setState({ user: null, isAuthenticated: false });
  });

  it("shows validation errors for an empty submission", async () => {
    render(<LoginForm />);

    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    expect(await screen.findByText(/email is required/i)).toBeInTheDocument();
    expect(await screen.findByText(/at least 6 characters/i)).toBeInTheDocument();
  });

  it("rejects an invalid email", async () => {
    render(<LoginForm />);

    await userEvent.type(screen.getByLabelText(/email/i), "not-an-email");
    await userEvent.type(screen.getByLabelText(/password/i), "password123");
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    expect(await screen.findByText(/valid email/i)).toBeInTheDocument();
  });

  it("logs the user in and redirects to the dashboard on valid submission", async () => {
    render(<LoginForm />);

    await userEvent.type(screen.getByLabelText(/email/i), "student@example.com");
    await userEvent.type(screen.getByLabelText(/password/i), "password123");
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    await waitFor(() => expect(useUserStore.getState().isAuthenticated).toBe(true));
    expect(useUserStore.getState().user?.email).toBe("student@example.com");
    await waitFor(() => expect(pushMock).toHaveBeenCalledWith("/dashboard"));
  });
});
