"use client";

import { BoxesIcon, DatabaseIcon, LayersIcon, RefreshCwIcon, RulerIcon, ServerIcon, Trash2Icon } from "lucide-react";

import { StatCard } from "@/components/knowledge-admin/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { useVectorStatistics } from "@/hooks/use-knowledge-admin";
import { ApiError } from "@/lib/api-client";

function formatBytes(bytes: number | null): string {
  if (bytes === null) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export function VectorStorePanel() {
  const { data: stats, isLoading, isError, error, refetch } = useVectorStatistics();

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Vector Store</CardTitle>
          <CardDescription>From GET /api/v1/knowledge/vector/statistics — live, not cached configuration.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {isError ? (
            <p className="text-sm text-destructive">
              {error instanceof ApiError ? error.message : "Could not load vector store statistics."}
            </p>
          ) : (
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <StatCard label="Collection Name" icon={DatabaseIcon} isLoading={isLoading} value={stats?.collection_name ?? "—"} />
              <StatCard label="Embedding Model" icon={LayersIcon} isLoading={isLoading} value={stats?.embedding_model ?? "—"} />
              <StatCard label="Dimensions" icon={RulerIcon} isLoading={isLoading} value={stats?.dimensions ?? "—"} />
              <StatCard
                label="Vector Store Status"
                icon={ServerIcon}
                isLoading={isLoading}
                value={
                  stats ? (
                    <Badge variant={stats.healthy ? "success" : "destructive"} className="capitalize">
                      {stats.healthy ? "Healthy" : "Unreachable"}
                    </Badge>
                  ) : (
                    "—"
                  )
                }
              />
              <StatCard label="Total Vectors" icon={BoxesIcon} isLoading={isLoading} value={stats?.vector_count ?? 0} />
              <StatCard
                label="Repository Count"
                icon={DatabaseIcon}
                isLoading={isLoading}
                value={stats?.repository_count ?? 0}
                hint="Total stored CKOs — compare against Total Vectors to spot unindexed CKOs"
              />
              <StatCard label="Disk Usage" icon={DatabaseIcon} isLoading={isLoading} value={formatBytes(stats?.disk_usage_bytes ?? null)} />
            </div>
          )}
          <p className="text-xs text-muted-foreground">
            Last Indexed: not tracked — Chroma records no per-collection last-write timestamp.
          </p>
          <Button variant="outline" size="sm" className="w-fit" onClick={() => void refetch()}>
            <RefreshCwIcon />
            Refresh
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Maintenance</CardTitle>
          <CardDescription>
            Per-object reindex/vector-removal is available from each object&apos;s detail page in the Knowledge
            Library. There is no bulk reindex-all/remove-deleted endpoint on the backend yet.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          <DisabledMaintenanceButton icon={RefreshCwIcon} label="Reindex All" />
          <DisabledMaintenanceButton icon={Trash2Icon} label="Remove Deleted Vectors" />
        </CardContent>
      </Card>
    </div>
  );
}

function DisabledMaintenanceButton({ icon: Icon, label }: { icon: React.ComponentType<{ className?: string }>; label: string }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <span>
          <Button variant="outline" size="sm" disabled>
            <Icon />
            {label}
          </Button>
        </span>
      </TooltipTrigger>
      <TooltipContent>No bulk endpoint exists for this action yet — use per-object actions on the detail page.</TooltipContent>
    </Tooltip>
  );
}
