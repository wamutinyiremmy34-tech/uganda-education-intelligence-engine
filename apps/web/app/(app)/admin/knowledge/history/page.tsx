"use client";

import { ImportHistory } from "@/components/knowledge-admin/import-history";

export default function ImportHistoryPage() {
  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Import History</h1>
        <p className="text-muted-foreground">Bulk JSON import runs from this session, and persisted document-processing jobs.</p>
      </div>
      <ImportHistory />
    </div>
  );
}
