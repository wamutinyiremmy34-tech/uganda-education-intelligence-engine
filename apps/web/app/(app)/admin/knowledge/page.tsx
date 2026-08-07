"use client";

import { DashboardOverview } from "@/components/knowledge-admin/dashboard-overview";

export default function KnowledgeManagementDashboardPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Knowledge Management</h1>
        <p className="text-muted-foreground">Overview of the curriculum knowledge base, imports, and retrieval infrastructure.</p>
      </div>
      <DashboardOverview />
    </div>
  );
}
