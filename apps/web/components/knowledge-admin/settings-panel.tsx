"use client";

import { InfoIcon } from "lucide-react";

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledgeSettings } from "@/hooks/use-knowledge-admin";
import { ApiError } from "@/lib/api-client";

function formatBytes(bytes: number): string {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(0)} MB`;
}

export function SettingsPanel() {
  const { data: settings, isLoading, isError, error } = useKnowledgeSettings();

  if (isLoading) {
    return (
      <div className="flex flex-col gap-4">
        <Skeleton className="h-24 w-full rounded-xl" />
        <Skeleton className="h-40 w-full rounded-xl" />
        <Skeleton className="h-40 w-full rounded-xl" />
      </div>
    );
  }

  if (isError || !settings) {
    return (
      <p className="py-12 text-center text-sm text-destructive">
        {error instanceof ApiError ? error.message : "Could not load GET /api/v1/knowledge/settings."}
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <Alert>
        <InfoIcon />
        <AlertTitle>Live configuration</AlertTitle>
        <AlertDescription>
          From GET /api/v1/knowledge/settings — the values actually governing knowledge acquisition/import right
          now, read directly from the backend&apos;s configuration. Changing them requires editing environment
          variables and redeploying the backend service; there is no write endpoint yet.
        </AlertDescription>
      </Alert>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Import Limits</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <SettingRow label="Maximum Files Per Request" value={String(settings.max_import_files_per_request)} />
          <SettingRow label="Maximum Upload Size (ZIP, total)" value={formatBytes(settings.max_import_zip_uncompressed_bytes)} />
          <SettingRow label="Maximum File Size (per JSON entry)" value={formatBytes(settings.max_import_file_uncompressed_bytes)} />
          <SettingRow label="Maximum ZIP Entry Count" value={settings.max_import_zip_entry_count.toLocaleString()} />
          <SettingRow label="Embedding Batch Size" value={String(settings.import_embedding_batch_size)} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Duplicate Detection</CardTitle>
          <CardDescription>Always runs cko_id and in-batch content-hash checks; deep-scan is opt-in.</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <SettingRow
            label="Mode"
            value={
              <Badge variant={settings.duplicate_detection_mode === "exact_and_deep" ? "success" : "secondary"}>
                {settings.duplicate_detection_mode === "exact_and_deep" ? "Exact + Deep Scan" : "Exact Only"}
              </Badge>
            }
          />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Processing</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <SettingRow label="Auto Index" value={<Badge variant="success">{settings.auto_indexing_enabled ? "Always on" : "Off"}</Badge>} />
          <SettingRow label="Auto Embedding" value={<Badge variant="success">{settings.auto_embedding_enabled ? "Always on" : "Off"}</Badge>} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Rate Limits</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-3">
          <SettingRow label="Bulk Import (POST /knowledge/import-json)" value={settings.rate_limit_import} />
          <SettingRow label="Document Upload (POST /knowledge/upload)" value={settings.rate_limit_upload} />
          <SettingRow label="Default" value={settings.rate_limit_default} />
        </CardContent>
      </Card>
    </div>
  );
}

function SettingRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex items-center justify-between gap-4 text-sm">
      <span className="text-muted-foreground">{label}</span>
      <span className="font-medium tabular-nums">{value}</span>
    </div>
  );
}
