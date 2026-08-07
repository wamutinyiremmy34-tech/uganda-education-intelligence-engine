"use client";

import * as React from "react";
import { motion } from "framer-motion";
import {
  AlertTriangleIcon,
  CheckCircle2Icon,
  ClockIcon,
  CopyIcon,
  DatabaseIcon,
  FileJsonIcon,
  FileWarningIcon,
  FolderIcon,
  Loader2Icon,
  UploadCloudIcon,
  XCircleIcon,
  XIcon,
} from "lucide-react";

import { StatCard } from "@/components/knowledge-admin/stat-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { useApiErrorToast } from "@/hooks/use-api-error-toast";
import { useBulkImport } from "@/hooks/use-bulk-import";
import { cn } from "@/lib/utils";
import { labelForFiles, useBulkImportStore } from "@/store/bulk-import-store";
import type { ImportOutcome, ImportReportData } from "@/types/api";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

const OUTCOME_CONFIG: Record<ImportOutcome, { label: string; variant: "secondary" | "warning" | "success" | "destructive" }> = {
  imported: { label: "Imported", variant: "success" },
  duplicate: { label: "Duplicate", variant: "warning" },
  invalid: { label: "Invalid", variant: "destructive" },
  embedding_failed: { label: "Embedding failed", variant: "destructive" },
  indexing_failed: { label: "Indexing failed", variant: "destructive" },
  database_failed: { label: "Database failed", variant: "destructive" },
};

// Folder upload via the non-standard `webkitdirectory` attribute — feature
// detected rather than assumed, since it's Chromium/Firefox/Safari-only,
// not a web standard (no TS lib.dom typing either, hence the cast below).
function supportsFolderUpload(): boolean {
  if (typeof document === "undefined") return false;
  return "webkitdirectory" in document.createElement("input");
}

export function BulkImportPanel() {
  const { queue, history, addFiles, removeFile, clearQueue, addHistoryEntry } = useBulkImportStore();
  const lastReport = history[0]?.report ?? null;
  const bulkImport = useBulkImport();
  const showErrorToast = useApiErrorToast();
  const [dragging, setDragging] = React.useState(false);
  const [elapsedMs, setElapsedMs] = React.useState(0);
  const fileInputRef = React.useRef<HTMLInputElement>(null);
  const folderInputRef = React.useRef<HTMLInputElement>(null);
  const [folderUploadSupported, setFolderUploadSupported] = React.useState(false);

  React.useEffect(() => {
    setFolderUploadSupported(supportsFolderUpload());
  }, []);

  React.useEffect(() => {
    // Optional chaining is defensive, not required in production (a real
    // useMutation() from React Query always returns a defined object) — it
    // only guards against a test-teardown race where a mocked hook can
    // momentarily resolve to undefined after a mock reset fires while this
    // effect is still scheduled.
    if (!bulkImport?.isPending) return;
    const start = Date.now();
    const interval = setInterval(() => setElapsedMs(Date.now() - start), 200);
    return () => clearInterval(interval);
  }, [bulkImport?.isPending]);

  const hasValidationErrors = queue.some((entry) => entry.validationError);
  const canImport = queue.length > 0 && !hasValidationErrors && !bulkImport.isPending;

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    addFiles(Array.from(files));
  };

  const handleImport = () => {
    const files = queue.map((entry) => entry.file);
    bulkImport.mutate(files, {
      onSuccess: (report) => {
        addHistoryEntry(labelForFiles(files), report);
        clearQueue();
      },
      onError: (error) => showErrorToast(error, { title: "Bulk import failed" }),
    });
  };

  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Import Canonical Knowledge Objects</CardTitle>
          <CardDescription>
            Single JSON files, multiple JSON files, or a single ZIP archive of JSON files. Files are validated,
            checked for duplicates, saved, embedded, and indexed automatically.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <motion.div
            data-testid="bulk-import-dropzone"
            animate={dragging ? { scale: 1.015 } : { scale: 1 }}
            transition={{ type: "spring", stiffness: 400, damping: 25 }}
            className={cn(
              "flex flex-col items-center gap-2 rounded-2xl border-2 border-dashed p-8 text-center transition-colors",
              dragging ? "border-primary bg-primary/5" : "border-border",
            )}
            onDragOver={(event) => {
              event.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(event) => {
              event.preventDefault();
              setDragging(false);
              handleFiles(event.dataTransfer.files);
            }}
          >
            <span className="flex size-14 items-center justify-center rounded-2xl bg-gradient-brand text-white shadow-glow-primary">
              <UploadCloudIcon className="size-6" />
            </span>
            <p className="text-sm font-medium">Drag and drop .json or .zip files here</p>
            <p className="text-xs text-muted-foreground">or</p>
            <div className="flex flex-wrap justify-center gap-2">
              <Button variant="outline" size="sm" onClick={() => fileInputRef.current?.click()}>
                Browse files
              </Button>
              {folderUploadSupported ? (
                <Button variant="outline" size="sm" onClick={() => folderInputRef.current?.click()}>
                  <FolderIcon />
                  Upload a folder
                </Button>
              ) : null}
            </div>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".json,.zip"
              className="hidden"
              aria-label="Upload JSON or ZIP files"
              onChange={(event) => handleFiles(event.target.files)}
            />
            {folderUploadSupported ? (
              <input
                ref={folderInputRef}
                type="file"
                multiple
                // @ts-expect-error -- non-standard attribute, feature-detected above; not in lib.dom.d.ts
                webkitdirectory=""
                className="hidden"
                aria-label="Upload a folder"
                onChange={(event) => handleFiles(event.target.files)}
              />
            ) : null}
          </motion.div>

          {queue.length > 0 ? (
            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between text-sm">
                <span className="text-muted-foreground">
                  {queue.length} file{queue.length === 1 ? "" : "s"} staged
                  {hasValidationErrors ? " — remove invalid files to continue" : ""}
                </span>
                <Button variant="ghost" size="sm" onClick={clearQueue} disabled={bulkImport.isPending}>
                  Clear all
                </Button>
              </div>
              <ul className="flex flex-col gap-2">
                {queue.map((entry) => (
                  <motion.li
                    key={entry.id}
                    initial={{ opacity: 0, y: 6 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="flex items-center gap-3 rounded-xl border border-border p-3 text-sm"
                  >
                    <FileJsonIcon className="size-4 shrink-0 text-muted-foreground" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{entry.file.name}</p>
                      <p className="text-xs text-muted-foreground">{formatBytes(entry.file.size)}</p>
                      {entry.validationError ? (
                        <p className="mt-1 flex items-center gap-1 text-xs text-destructive">
                          <AlertTriangleIcon className="size-3" />
                          {entry.validationError}
                        </p>
                      ) : null}
                    </div>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="size-7"
                      onClick={() => removeFile(entry.id)}
                      disabled={bulkImport.isPending}
                      aria-label={`Remove ${entry.file.name}`}
                    >
                      <XIcon className="size-3.5" />
                    </Button>
                  </motion.li>
                ))}
              </ul>
            </div>
          ) : null}

          {bulkImport.isPending ? (
            <div className="flex flex-col gap-2 rounded-xl border border-border p-4">
              <div className="flex items-center gap-2 text-sm font-medium">
                <Loader2Icon className="size-4 animate-spin" />
                Importing {queue.length} file{queue.length === 1 ? "" : "s"}…
              </div>
              {/* Full-width pulsing bar rather than a value-driven fill — the
                  synchronous import endpoint gives no per-file progress
                  signal, so an indeterminate "working" indicator is the
                  honest representation here. */}
              <Progress value={100} className="h-1.5 [&>div]:animate-pulse" />
              <p className="flex items-center gap-1 text-xs text-muted-foreground">
                <ClockIcon className="size-3" />
                Elapsed: {(elapsedMs / 1000).toFixed(1)}s — per-file progress isn&apos;t available from this endpoint
                yet, so this is an indeterminate wait rather than an estimate.
              </p>
            </div>
          ) : (
            <Button onClick={handleImport} disabled={!canImport} loading={bulkImport.isPending}>
              <UploadCloudIcon />
              Import {queue.length > 0 ? `${queue.length} file${queue.length === 1 ? "" : "s"}` : ""}
            </Button>
          )}
        </CardContent>
      </Card>

      {lastReport ? <ImportReportSummary report={lastReport} /> : null}
    </div>
  );
}

function ImportReportSummary({ report }: { report: ImportReportData }) {
  const successRate = report.total_files > 0 ? Math.round((report.imported / report.total_files) * 100) : 0;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          {report.success ? (
            <CheckCircle2Icon className="size-5 text-success" />
          ) : (
            <FileWarningIcon className="size-5 text-warning" />
          )}
          Import {report.success ? "completed" : "completed with issues"}
        </CardTitle>
        <CardDescription>
          {report.total_files} file{report.total_files === 1 ? "" : "s"} processed in {report.duration_seconds.toFixed(2)}s
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <StatCard label="Imported" icon={CheckCircle2Icon} value={report.imported} />
          <StatCard label="Duplicates" icon={CopyIcon} value={report.duplicates} />
          <StatCard label="Invalid" icon={AlertTriangleIcon} value={report.invalid} />
          <StatCard label="Embedding Failures" icon={XCircleIcon} value={report.embedding_failures} />
          <StatCard label="Index Failures" icon={DatabaseIcon} value={report.indexing_failures} />
          <StatCard label="Database Failures" icon={XCircleIcon} value={report.database_failures} />
          <StatCard label="Duration" icon={ClockIcon} value={`${report.duration_seconds.toFixed(1)}s`} />
          <StatCard label="Success Rate" icon={CheckCircle2Icon} value={`${successRate}%`} />
        </div>

        {report.items.length > 0 ? (
          <div className="flex flex-col gap-2">
            <p className="text-sm font-medium">Import log</p>
            <ul className="flex max-h-64 flex-col gap-1 overflow-y-auto rounded-lg border border-border p-2">
              {report.items.map((item, index) => (
                <li key={`${item.source_name}-${index}`} className="flex items-center justify-between gap-2 py-1 text-sm">
                  <span className="min-w-0 flex-1 truncate">{item.source_name}</span>
                  <Badge variant={OUTCOME_CONFIG[item.outcome].variant}>{OUTCOME_CONFIG[item.outcome].label}</Badge>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
