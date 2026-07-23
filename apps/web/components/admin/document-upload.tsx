"use client";

import * as React from "react";
import { useQueryClient } from "@tanstack/react-query";
import { AlertTriangleIcon, CheckCircle2Icon, CopyIcon, FileIcon, Loader2Icon, UploadCloudIcon } from "lucide-react";
import { motion } from "framer-motion";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { useApiErrorToast } from "@/hooks/use-api-error-toast";
import { useProcessDocument, useUploadDocument } from "@/hooks/use-admin-documents";
import { cn } from "@/lib/utils";
import { useAdminDocumentsStore, type DocumentStatus } from "@/store/admin-documents-store";

const ACCEPTED_EXTENSIONS = [".pdf", ".docx", ".txt", ".md"];

function isAcceptedFile(file: File): boolean {
  const name = file.name.toLowerCase();
  return ACCEPTED_EXTENSIONS.some((ext) => name.endsWith(ext));
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function isDuplicateMessage(message: string): boolean {
  return message.toLowerCase().includes("duplicate");
}

const STATUS_CONFIG: Record<DocumentStatus, { label: string; variant: "secondary" | "warning" | "success" | "destructive" }> = {
  uploading: { label: "Uploading", variant: "secondary" },
  uploaded: { label: "Uploaded", variant: "secondary" },
  processing: { label: "Processing", variant: "warning" },
  completed: { label: "Completed", variant: "success" },
  failed: { label: "Failed", variant: "destructive" },
};

export function DocumentUpload() {
  const { documents, addDocument, updateDocument } = useAdminDocumentsStore();
  const uploadDocument = useUploadDocument();
  const processDocument = useProcessDocument();
  const showErrorToast = useApiErrorToast();
  const queryClient = useQueryClient();
  const [dragging, setDragging] = React.useState(false);
  const inputRef = React.useRef<HTMLInputElement>(null);

  const handleFiles = (files: FileList | null) => {
    if (!files) return;
    for (const file of Array.from(files)) {
      if (!isAcceptedFile(file)) {
        toast.error("Unsupported file type", { description: `${file.name} must be a PDF, DOCX, TXT, or Markdown file.` });
        continue;
      }
      void ingest(file);
    }
  };

  const ingest = async (file: File) => {
    const localId = crypto.randomUUID();
    addDocument({ id: localId, filename: file.name, sizeBytes: file.size, status: "uploading" });

    uploadDocument.mutate(file, {
      onSuccess: (uploadResult) => {
        updateDocument(localId, { status: "uploaded" });
        processDocument.mutate(uploadResult.document_id, {
          onSuccess: (processResult) => {
            const isDuplicate = [...processResult.errors, ...processResult.warnings].some(isDuplicateMessage);
            const qualityScore = processResult.quality_score ?? undefined;

            if (processResult.errors.length > 0) {
              updateDocument(localId, {
                status: "failed",
                errorMessage: processResult.errors.join(" "),
                qualityScore,
                isDuplicate,
              });
              return;
            }

            updateDocument(localId, {
              status: "completed",
              ckoCount: processResult.cko_ids.length,
              qualityScore,
              isDuplicate,
            });
            void queryClient.invalidateQueries({ queryKey: ["knowledge-statistics"] });
          },
          onError: (error) => handleUploadError(localId, error),
        });
      },
      onError: (error) => handleUploadError(localId, error),
    });
  };

  const handleUploadError = (localId: string, error: unknown) => {
    updateDocument(localId, { status: "failed", errorMessage: error instanceof Error ? error.message : "Upload failed." });
    showErrorToast(error, { title: "Upload failed" });
  };

  return (
    <Card>
      <CardHeader>
        <CardTitle>Upload curriculum documents</CardTitle>
        <CardDescription>
          PDF, DOCX, TXT, or Markdown. Documents are validated, extracted, checked for duplicates, and
          quality-scored automatically.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <motion.div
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
          <p className="text-sm font-medium">Drag and drop files here</p>
          <p className="text-xs text-muted-foreground">or</p>
          <Button variant="outline" size="sm" onClick={() => inputRef.current?.click()}>
            Browse files
          </Button>
          <input
            ref={inputRef}
            type="file"
            multiple
            accept=".pdf,.docx,.txt,.md"
            className="hidden"
            onChange={(event) => handleFiles(event.target.files)}
          />
        </motion.div>

        {documents.length > 0 ? (
          <ul className="flex flex-col gap-2">
            {documents.map((doc) => {
              const inFlight = doc.status === "uploading" || doc.status === "processing";
              return (
                <motion.li
                  key={doc.id}
                  initial={{ opacity: 0, y: 6 }}
                  animate={{ opacity: 1, y: 0 }}
                  className="flex flex-col gap-2 rounded-xl border border-border p-3 text-sm"
                >
                  <div className="flex items-center gap-3">
                    <FileIcon className="size-4 shrink-0 text-muted-foreground" />
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium">{doc.filename}</p>
                      <p className="text-xs text-muted-foreground">
                        {formatBytes(doc.sizeBytes)}
                        {doc.ckoCount !== undefined ? ` · ${doc.ckoCount} knowledge objects` : ""}
                        {doc.qualityScore !== undefined ? ` · quality ${doc.qualityScore.toFixed(0)}%` : ""}
                      </p>
                      {doc.isDuplicate ? (
                        <Badge variant="warning" className="mt-1 w-fit gap-1">
                          <CopyIcon className="size-3" />
                          Possible duplicate detected
                        </Badge>
                      ) : null}
                      {doc.errorMessage ? (
                        <p className="mt-1 flex items-center gap-1 text-xs text-destructive">
                          <AlertTriangleIcon className="size-3" />
                          {doc.errorMessage}
                        </p>
                      ) : null}
                    </div>
                    {inFlight ? (
                      <Loader2Icon className="size-4 animate-spin text-muted-foreground" />
                    ) : doc.status === "completed" ? (
                      <CheckCircle2Icon className="size-4 text-success" />
                    ) : null}
                    <Badge variant={STATUS_CONFIG[doc.status].variant}>{STATUS_CONFIG[doc.status].label}</Badge>
                  </div>
                  {inFlight ? <Progress value={doc.status === "uploading" ? 35 : 75} className="h-1.5" /> : null}
                </motion.li>
              );
            })}
          </ul>
        ) : null}
      </CardContent>
    </Card>
  );
}
