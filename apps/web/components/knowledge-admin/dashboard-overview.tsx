"use client";

import Link from "next/link";
import { formatDistanceToNow } from "date-fns";
import {
  AlertTriangleIcon,
  BookOpenIcon,
  BoxesIcon,
  CopyIcon,
  DatabaseIcon,
  FlaskConicalIcon,
  GraduationCapIcon,
  LibraryIcon,
  ServerIcon,
  UploadCloudIcon,
  XCircleIcon,
} from "lucide-react";

import { JobStatusBadge } from "@/components/knowledge-admin/job-status-badge";
import { StatCard } from "@/components/knowledge-admin/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { useAdminHealth } from "@/hooks/use-admin-health";
import { useKnowledgeStatistics } from "@/hooks/use-admin-documents";
import { useKnowledgeAnalytics } from "@/hooks/use-knowledge-admin";
import { useImportHistory, useKnowledgeJobs } from "@/hooks/use-knowledge-jobs";

export function DashboardOverview() {
  const { data: stats, isLoading: statsLoading, isError: statsError } = useKnowledgeStatistics();
  const { data: health, isLoading: healthLoading, isError: healthError } = useAdminHealth();
  const { data: jobsData, isLoading: jobsLoading } = useKnowledgeJobs();
  const { data: analytics, isLoading: analyticsLoading, isError: analyticsError } = useKnowledgeAnalytics();
  const { data: importHistory, isLoading: importHistoryLoading, isError: importHistoryError } = useImportHistory(1, 1);

  const recentJobs = [...(jobsData?.jobs ?? [])]
    .sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime())
    .slice(0, 5);

  const totalSubjects = stats ? Object.keys(stats.subjects_detected).length : null;
  const totalGrades = stats ? Object.keys(stats.classes_detected).length : null;
  const totalTopics = analytics ? Object.keys(analytics.topics_distribution).length : null;
  const importedToday = analytics ? (analytics.imports_per_day.at(-1)?.count ?? 0) : null;

  return (
    <div className="flex flex-col gap-6">
      {/* Stat cards */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
        <StatCard
          label="Total CKOs"
          icon={DatabaseIcon}
          isLoading={statsLoading}
          value={statsError ? "—" : (stats?.ckos_generated ?? 0)}
        />
        <StatCard
          label="Total Subjects"
          icon={BookOpenIcon}
          isLoading={statsLoading}
          value={statsError ? "—" : (totalSubjects ?? 0)}
        />
        <StatCard
          label="Total Topics"
          icon={LibraryIcon}
          isLoading={analyticsLoading}
          value={analyticsError ? "—" : (totalTopics ?? 0)}
        />
        <StatCard
          label="Total Grades"
          icon={GraduationCapIcon}
          isLoading={statsLoading}
          value={statsError ? "—" : (totalGrades ?? 0)}
        />
        <StatCard
          label="Total Imports"
          icon={UploadCloudIcon}
          isLoading={importHistoryLoading}
          value={importHistoryError ? "—" : (importHistory?.pagination.total_items ?? 0)}
          hint="Persisted bulk-JSON-import runs"
        />
        <StatCard
          label="Imports Today"
          icon={UploadCloudIcon}
          isLoading={analyticsLoading}
          value={analyticsError ? "—" : (importedToday ?? 0)}
          hint="Bulk-import runs completed today"
        />
        <StatCard
          label="Total Embeddings"
          icon={BoxesIcon}
          isLoading={statsLoading}
          value={statsError ? "—" : (stats?.embedded_count ?? 0)}
        />
        <StatCard
          label="Duplicate Files Skipped"
          icon={CopyIcon}
          isLoading={statsLoading}
          value={statsError ? "—" : (stats?.exact_duplicate_file_groups ?? 0)}
        />
        <StatCard
          label="Failed Imports"
          icon={XCircleIcon}
          isLoading={statsLoading}
          value={statsError ? "—" : (stats?.failed_documents.length ?? 0)}
        />
        <StatCard
          label="Vector Store Status"
          icon={ServerIcon}
          isLoading={healthLoading}
          value={
            healthError || !health ? (
              <Badge variant="destructive">Unreachable</Badge>
            ) : (
              <Badge variant="success" className="capitalize">
                {health.status}
              </Badge>
            )
          }
          hint="From the overall service health check — no ChromaDB-specific probe yet"
        />
        <StatCard
          label="Knowledge Repository Status"
          icon={DatabaseIcon}
          isLoading={statsLoading}
          value={
            statsError ? (
              <Badge variant="destructive">Unreachable</Badge>
            ) : (
              <Badge variant="success">Healthy</Badge>
            )
          }
        />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        {/* Recent activity */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent activity</CardTitle>
            <CardDescription>Latest document-processing jobs</CardDescription>
          </CardHeader>
          <CardContent>
            {jobsLoading ? (
              <div className="flex flex-col gap-2">
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
                <Skeleton className="h-10 w-full" />
              </div>
            ) : recentJobs.length === 0 ? (
              <EmptyState
                icon={UploadCloudIcon}
                title="No activity yet"
                description="Document-processing jobs will appear here once documents are uploaded."
              />
            ) : (
              <ul className="flex flex-col gap-3">
                {recentJobs.map((job) => (
                  <li key={job.job_id} className="flex items-center justify-between gap-3 text-sm">
                    <div className="min-w-0">
                      <p className="truncate font-medium">{job.filename}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}
                      </p>
                    </div>
                    <JobStatusBadge job={job} />
                  </li>
                ))}
              </ul>
            )}
            <Button variant="link" asChild className="mt-2 h-auto px-0">
              <Link href="/admin/knowledge/history">View full import history →</Link>
            </Button>
          </CardContent>
        </Card>

        {/* Recent errors */}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent errors</CardTitle>
            <CardDescription>Documents that failed processing</CardDescription>
          </CardHeader>
          <CardContent>
            {statsLoading ? (
              <Skeleton className="h-16 w-full" />
            ) : !stats || stats.failed_documents.length === 0 ? (
              <EmptyState icon={AlertTriangleIcon} title="No failures" description="Nothing has failed processing recently." />
            ) : (
              <ul className="flex flex-col gap-3">
                {stats.failed_documents.slice(0, 5).map((doc) => (
                  <li key={doc.job_id} className="text-sm">
                    <p className="font-medium">{doc.filename}</p>
                    <p className="truncate text-xs text-destructive">{doc.errors[0] ?? "Unknown error"}</p>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Quick actions */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Quick actions</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button asChild>
            <Link href="/admin/knowledge/import">
              <UploadCloudIcon />
              Bulk import knowledge
            </Link>
          </Button>
          <Button variant="outline" asChild>
            <Link href="/admin/knowledge/library">
              <LibraryIcon />
              Browse knowledge library
            </Link>
          </Button>
          <Button variant="outline" asChild>
            <Link href="/admin/knowledge/playground">
              <FlaskConicalIcon />
              Open retrieval playground
            </Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
