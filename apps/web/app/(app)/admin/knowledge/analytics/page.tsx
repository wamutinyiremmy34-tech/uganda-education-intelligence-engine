"use client";

import { AnalyticsPanel } from "@/components/knowledge-admin/analytics-panel";

export default function AnalyticsPage() {
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Analytics</h1>
        <p className="text-muted-foreground">Knowledge base composition and trends.</p>
      </div>
      <AnalyticsPanel />
    </div>
  );
}
