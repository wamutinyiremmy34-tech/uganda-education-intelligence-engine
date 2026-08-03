// This layout is a Server Component — no "use client" here.
// RequireAuth and AppShell are Client Components themselves; wrapping them
// in a server layout means Next.js can start streaming the shell HTML to
// the browser immediately while the JS bundle hydrates, instead of waiting
// for the entire client tree to execute first.
import { RequireAuth } from "@/components/auth/require-auth";
import { AppShell } from "@/components/layout/app-shell";

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireAuth>
      <AppShell>{children}</AppShell>
    </RequireAuth>
  );
}
