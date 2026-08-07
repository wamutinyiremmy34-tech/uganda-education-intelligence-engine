"use client";

import { RequireAuth } from "@/components/auth/require-auth";
import { KnowledgeAdminShell } from "@/components/knowledge-admin/knowledge-admin-shell";

/**
 * Section-wide gate for every page under /admin/knowledge — strictly
 * super_administrator, stricter than the existing /admin route (which
 * allows administrator too via ADMIN_TIER_ROLES). Individual pages below
 * do not repeat this check.
 */
export default function KnowledgeManagementLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireAuth allowedRoles={["super_admin"]}>
      <KnowledgeAdminShell>{children}</KnowledgeAdminShell>
    </RequireAuth>
  );
}
