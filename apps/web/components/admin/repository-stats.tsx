"use client";

import type { ReactNode } from "react";
import { ActivityIcon, AlertTriangleIcon, CopyIcon, DatabaseIcon, LayersIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useAdminHealth } from "@/hooks/use-admin-health";
import { useKnowledgeStatistics } from "@/hooks/use-admin-documents";

function StatRow({ label, value }: { label: string; value: ReactNode }) {
  return (
    <div className="flex items-center justify-between text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium tabular-nums">{value}</span>
    </div>
  );
}

export function RepositoryStats() {
  const { data: health, isLoading: healthLoading, isError: healthError } = useAdminHealth();
  const { data: stats, isLoading: statsLoading, isError: statsError } = useKnowledgeStatistics();

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <span className="flex size-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
              <ActivityIcon className="size-4" />
            </span>
            Service health
          </CardTitle>
          <CardDescription>Live from GET /api/v1/admin/health</CardDescription>
        </CardHeader>
        <CardContent>
          {healthLoading ? (
            <Skeleton className="h-6 w-32" />
          ) : healthError || !health ? (
            <Badge variant="destructive">Unreachable</Badge>
          ) : (
            <div className="flex flex-col gap-1 text-sm">
              <Badge variant="success" className="w-fit capitalize">
                {health.status}
              </Badge>
              <p className="text-muted-foreground">
                v{health.version} · {health.environment}
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-base">
            <span className="flex size-8 items-center justify-center rounded-lg bg-primary/10 text-primary">
              <DatabaseIcon className="size-4" />
            </span>
            Repository statistics
          </CardTitle>
          <CardDescription>Live from GET /api/v1/knowledge/statistics</CardDescription>
        </CardHeader>
        <CardContent>
          {statsLoading ? (
            <div className="flex flex-col gap-2">
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-full" />
              <Skeleton className="h-4 w-full" />
            </div>
          ) : statsError || !stats ? (
            <Badge variant="destructive">Unreachable</Badge>
          ) : (
            <div className="flex flex-col gap-2">
              <StatRow label="Documents processed" value={stats.documents_processed} />
              <StatRow label="Knowledge objects generated" value={stats.ckos_generated} />
              <StatRow
                label="Embedded / indexed"
                value={`${stats.embedded_count} / ${stats.ckos_generated}`}
              />
              <StatRow
                label="Quality gate pass rate"
                value={
                  stats.quality_distribution.total > 0
                    ? `${stats.quality_distribution.passed} / ${stats.quality_distribution.total}`
                    : "—"
                }
              />
              {stats.exact_duplicate_file_groups > 0 || stats.near_duplicate_ckos_flagged > 0 ? (
                <div className="mt-1 flex flex-wrap gap-2">
                  {stats.exact_duplicate_file_groups > 0 ? (
                    <Badge variant="warning" className="gap-1">
                      <CopyIcon className="size-3" />
                      {stats.exact_duplicate_file_groups} duplicate file group
                      {stats.exact_duplicate_file_groups === 1 ? "" : "s"}
                    </Badge>
                  ) : null}
                  {stats.near_duplicate_ckos_flagged > 0 ? (
                    <Badge variant="warning" className="gap-1">
                      <LayersIcon className="size-3" />
                      {stats.near_duplicate_ckos_flagged} near-duplicate{" "}
                      {stats.near_duplicate_ckos_flagged === 1 ? "match" : "matches"}
                    </Badge>
                  ) : null}
                </div>
              ) : null}
              {stats.failed_documents.length > 0 ? (
                <Badge variant="destructive" className="mt-1 w-fit gap-1">
                  <AlertTriangleIcon className="size-3" />
                  {stats.failed_documents.length} failed document{stats.failed_documents.length === 1 ? "" : "s"}
                </Badge>
              ) : null}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
