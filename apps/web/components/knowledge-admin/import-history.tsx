"use client";

import * as React from "react";
import { formatDistanceToNow } from "date-fns";
import { CheckCircle2Icon, DownloadIcon, EyeIcon, FileWarningIcon, RefreshCwIcon } from "lucide-react";

import { JobStatusBadge, jobHasFailed } from "@/components/knowledge-admin/job-status-badge";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { Pagination } from "@/components/ui/pagination";
import { Skeleton } from "@/components/ui/skeleton";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useApiErrorToast } from "@/hooks/use-api-error-toast";
import { useImportHistory, useKnowledgeJobs, useRetryKnowledgeJob } from "@/hooks/use-knowledge-jobs";
import { ApiError } from "@/lib/api-client";
import type { ImportJobRecordData } from "@/types/api";

function downloadReport(record: ImportJobRecordData) {
  const blob = new Blob([JSON.stringify(record.report, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = `import-report-${record.import_job_id}.json`;
  anchor.click();
  URL.revokeObjectURL(url);
}

export function ImportHistory() {
  const [page, setPage] = React.useState(1);
  const { data, isLoading, isError, error } = useImportHistory(page);
  const [viewing, setViewing] = React.useState<ImportJobRecordData | null>(null);

  return (
    <Tabs defaultValue="bulk-imports">
      <TabsList>
        <TabsTrigger value="bulk-imports">Bulk JSON Imports</TabsTrigger>
        <TabsTrigger value="document-jobs">Document Processing Jobs</TabsTrigger>
      </TabsList>

      <TabsContent value="bulk-imports" className="flex flex-col gap-4">
        {isLoading ? (
          <div className="flex flex-col gap-2">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : isError ? (
          <p className="py-8 text-center text-sm text-destructive">
            {error instanceof ApiError ? error.message : "Something went wrong while loading import history."}
          </p>
        ) : !data || data.data.length === 0 ? (
          <EmptyState
            icon={FileWarningIcon}
            title="No bulk imports yet"
            description="Run a bulk import to see its report here."
          />
        ) : (
          <>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Date</TableHead>
                  <TableHead>Files</TableHead>
                  <TableHead>Imported</TableHead>
                  <TableHead>Duplicates</TableHead>
                  <TableHead>Failures</TableHead>
                  <TableHead>Duration</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>By</TableHead>
                  <TableHead>Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {data.data.map((record) => {
                  const failures =
                    record.report.invalid +
                    record.report.embedding_failures +
                    record.report.indexing_failures +
                    record.report.database_failures;
                  return (
                    <TableRow key={record.import_job_id}>
                      <TableCell>{formatDistanceToNow(new Date(record.created_at), { addSuffix: true })}</TableCell>
                      <TableCell className="max-w-48 truncate">{record.source_label}</TableCell>
                      <TableCell>{record.report.imported}</TableCell>
                      <TableCell>{record.report.duplicates}</TableCell>
                      <TableCell>{failures}</TableCell>
                      <TableCell>{record.report.duration_seconds.toFixed(1)}s</TableCell>
                      <TableCell>
                        {record.report.success ? (
                          <Badge variant="success">Success</Badge>
                        ) : (
                          <Badge variant="warning">Issues</Badge>
                        )}
                      </TableCell>
                      <TableCell className="max-w-32 truncate text-xs text-muted-foreground">{record.created_by}</TableCell>
                      <TableCell>
                        <div className="flex gap-1">
                          <Button variant="ghost" size="sm" onClick={() => setViewing(record)}>
                            <EyeIcon />
                            View
                          </Button>
                          <Button variant="ghost" size="sm" onClick={() => downloadReport(record)}>
                            <DownloadIcon />
                            Download
                          </Button>
                        </div>
                      </TableCell>
                    </TableRow>
                  );
                })}
              </TableBody>
            </Table>
            <Pagination page={page} pageCount={data.pagination.total_pages} onPageChange={setPage} />
          </>
        )}
      </TabsContent>

      <TabsContent value="document-jobs">
        <DocumentJobsTable />
      </TabsContent>

      <Dialog open={viewing !== null} onOpenChange={(open) => !open && setViewing(null)}>
        <DialogContent className="max-h-[80vh] max-w-2xl overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{viewing?.source_label}</DialogTitle>
          </DialogHeader>
          {viewing ? (
            <div className="flex flex-col gap-3">
              <ul className="flex flex-col gap-1">
                {viewing.report.items.map((item, index) => (
                  <li key={`${item.source_name}-${index}`} className="flex items-center justify-between gap-2 text-sm">
                    <span className="min-w-0 flex-1 truncate">{item.source_name}</span>
                    <Badge variant="outline" className="capitalize">
                      {item.outcome.replace(/_/g, " ")}
                    </Badge>
                  </li>
                ))}
              </ul>
              <pre className="overflow-x-auto rounded-lg bg-muted p-3 text-xs">{JSON.stringify(viewing.report, null, 2)}</pre>
            </div>
          ) : null}
        </DialogContent>
      </Dialog>
    </Tabs>
  );
}

function DocumentJobsTable() {
  const { data, isLoading, isError, error } = useKnowledgeJobs();
  const retryJob = useRetryKnowledgeJob();
  const showErrorToast = useApiErrorToast();

  if (isLoading) {
    return (
      <div className="flex flex-col gap-2">
        <Skeleton className="h-10 w-full" />
        <Skeleton className="h-10 w-full" />
      </div>
    );
  }

  if (isError) {
    return (
      <p className="py-8 text-center text-sm text-destructive">
        {error instanceof ApiError ? error.message : "Something went wrong while loading document jobs."}
      </p>
    );
  }

  if (!data || data.jobs.length === 0) {
    return <EmptyState icon={CheckCircle2Icon} title="No document jobs yet" description="Uploaded documents will appear here once processed." />;
  }

  return (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Date</TableHead>
          <TableHead>Filename</TableHead>
          <TableHead>CKOs Generated</TableHead>
          <TableHead>Quality</TableHead>
          <TableHead>Status</TableHead>
          <TableHead>Actions</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {data.jobs.map((job) => (
          <TableRow key={job.job_id}>
            <TableCell>{formatDistanceToNow(new Date(job.created_at), { addSuffix: true })}</TableCell>
            <TableCell className="max-w-48 truncate">{job.filename}</TableCell>
            <TableCell>{job.cko_ids.length}</TableCell>
            <TableCell>{job.quality_score !== null ? `${job.quality_score.toFixed(0)}%` : "—"}</TableCell>
            <TableCell>
              <JobStatusBadge job={job} />
            </TableCell>
            <TableCell>
              {jobHasFailed(job) ? (
                <Button
                  variant="ghost"
                  size="sm"
                  loading={retryJob.isPending}
                  onClick={() =>
                    retryJob.mutate(job.job_id, { onError: (err) => showErrorToast(err, { title: "Retry failed" }) })
                  }
                >
                  <RefreshCwIcon />
                  Retry
                </Button>
              ) : null}
            </TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  );
}
