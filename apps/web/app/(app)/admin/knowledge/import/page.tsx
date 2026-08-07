"use client";

import { BulkImportPanel } from "@/components/knowledge-admin/bulk-import-panel";

export default function BulkImportPage() {
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Bulk Import</h1>
        <p className="text-muted-foreground">
          Import already-generated Canonical Knowledge Object JSON — single files, multiple files, or a ZIP archive.
        </p>
      </div>
      <BulkImportPanel />
    </div>
  );
}
