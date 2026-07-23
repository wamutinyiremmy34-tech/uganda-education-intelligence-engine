"use client";

import { RequireAuth } from "@/components/auth/require-auth";
import { AppShell } from "@/components/layout/app-shell";
import { DocumentUpload } from "@/components/admin/document-upload";
import { RepositoryStats } from "@/components/admin/repository-stats";

export default function AdminPage() {
  return (
    <RequireAuth allowedRoles={["admin"]}>
      <AppShell>
        <div className="mx-auto flex max-w-4xl flex-col gap-6 px-4 py-6 sm:px-6">
          <div>
            <h1 className="text-2xl font-bold tracking-tight">Admin</h1>
            <p className="text-muted-foreground">Upload and monitor curriculum documents.</p>
          </div>
          <RepositoryStats />
          <DocumentUpload />
        </div>
      </AppShell>
    </RequireAuth>
  );
}
