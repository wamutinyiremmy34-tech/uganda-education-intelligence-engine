"use client";

import { AppShell } from "@/components/layout/app-shell";
import { RequireAuth } from "@/components/auth/require-auth";
import { LearningSessionCard } from "@/components/dashboard/learning-session-card";
import { ProgressCards } from "@/components/dashboard/progress-cards";
import { QuickActions } from "@/components/dashboard/quick-actions";
import { RecentQuestions } from "@/components/dashboard/recent-questions";
import { SubjectGrid } from "@/components/dashboard/subject-grid";
import { useUserStore } from "@/store/user-store";

export default function DashboardPage() {
  return (
    <RequireAuth>
      <AppShell>
        <DashboardContent />
      </AppShell>
    </RequireAuth>
  );
}

function DashboardContent() {
  const name = useUserStore((state) => state.user?.name);

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Welcome back{name ? `, ${name}` : ""}</h1>
        <p className="text-muted-foreground">Here&apos;s what&apos;s happening with your learning.</p>
      </div>

      <QuickActions />
      <ProgressCards />

      <div className="grid gap-6 lg:grid-cols-2">
        <LearningSessionCard />
        <RecentQuestions />
      </div>

      <SubjectGrid />
    </div>
  );
}
