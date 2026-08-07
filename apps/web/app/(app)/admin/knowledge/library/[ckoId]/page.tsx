"use client";

import * as React from "react";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import { CheckCircle2Icon, DownloadIcon, PencilIcon, RefreshCwIcon, TrashIcon, XCircleIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import { EmptyState } from "@/components/ui/empty-state";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { useApiErrorToast } from "@/hooks/use-api-error-toast";
import { useDeleteKnowledge, useKnowledgeDetail, useReindexKnowledge, useUpdateKnowledge } from "@/hooks/use-knowledge-library";
import { ApiError } from "@/lib/api-client";
import { CKO_STATUS_LABELS, EDUCATION_LEVEL_LABELS, SUBJECT_AREA_LABELS } from "@/types/curriculum";

export default function KnowledgeDetailPage() {
  const params = useParams<{ ckoId: string }>();
  const router = useRouter();
  const ckoId = decodeURIComponent(params.ckoId);
  const { data, error, isLoading, isError } = useKnowledgeDetail(ckoId);
  const showErrorToast = useApiErrorToast();

  const updateKnowledge = useUpdateKnowledge(ckoId);
  const reindexKnowledge = useReindexKnowledge(ckoId);
  const deleteKnowledge = useDeleteKnowledge();

  const [editOpen, setEditOpen] = React.useState(false);
  const [deleteOpen, setDeleteOpen] = React.useState(false);
  const [tagsInput, setTagsInput] = React.useState("");
  const [isVerified, setIsVerified] = React.useState(false);

  React.useEffect(() => {
    if (data) {
      setTagsInput(data.tags.join(", "));
      setIsVerified(data.is_verified);
    }
  }, [data]);

  const handleSaveEdit = () => {
    updateKnowledge.mutate(
      { tags: tagsInput.split(",").map((t) => t.trim()).filter(Boolean), is_verified: isVerified },
      {
        onSuccess: () => {
          toast.success("Metadata updated");
          setEditOpen(false);
        },
        onError: (err) => showErrorToast(err, { title: "Update failed" }),
      },
    );
  };

  const handleReindex = () => {
    reindexKnowledge.mutate(undefined, {
      onSuccess: (result) => toast.success(result.status === "reindexed" ? "Reindexed" : "Indexed"),
      onError: (err) => showErrorToast(err, { title: "Reindex failed" }),
    });
  };

  const handleDelete = () => {
    deleteKnowledge.mutate(ckoId, {
      onSuccess: () => {
        toast.success("Knowledge object deleted");
        router.push("/admin/knowledge/library");
      },
      onError: (err) => {
        showErrorToast(err, { title: "Delete failed" });
        setDeleteOpen(false);
      },
    });
  };

  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Knowledge Object</h1>
          <p className="font-mono text-sm text-muted-foreground">{ckoId}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="outline" size="sm" onClick={() => setEditOpen(true)} disabled={!data}>
            <PencilIcon />
            Edit Metadata
          </Button>
          <Button variant="outline" size="sm" onClick={handleReindex} loading={reindexKnowledge.isPending} disabled={!data}>
            <RefreshCwIcon />
            Reindex
          </Button>
          <Button variant="destructive" size="sm" onClick={() => setDeleteOpen(true)} disabled={!data}>
            <TrashIcon />
            Delete
          </Button>
        </div>
      </div>

      {isLoading ? (
        <div className="flex flex-col gap-4">
          <Skeleton className="h-40 w-full rounded-xl" />
          <Skeleton className="h-64 w-full rounded-xl" />
        </div>
      ) : isError ? (
        <p className="py-12 text-center text-sm text-destructive">
          {error instanceof ApiError ? error.message : "Something went wrong while loading this knowledge object."}
        </p>
      ) : data ? (
        <Tabs defaultValue="overview">
          <TabsList>
            <TabsTrigger value="overview">Overview</TabsTrigger>
            <TabsTrigger value="raw">Raw JSON</TabsTrigger>
          </TabsList>

          <TabsContent value="overview" className="flex flex-col gap-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Metadata</CardTitle>
              </CardHeader>
              <CardContent>
                <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm sm:grid-cols-3">
                  <Field label="CKO ID" value={data.cko_id} mono />
                  <Field label="Title" value={data.display_title} />
                  <Field label="Subject" value={SUBJECT_AREA_LABELS[data.subject_area] ?? data.subject_area} />
                  <Field label="Education Level" value={EDUCATION_LEVEL_LABELS[data.education_level] ?? data.education_level} />
                  <Field label="Grade" value={data.grade_or_year} />
                  <Field label="Topic" value={data.topic_name} />
                  <Field label="Curriculum Version" value={data.curriculum_version_id ?? "—"} />
                  <Field label="Knowledge Type" value={CKO_STATUS_LABELS[data.status] ?? data.status} />
                  <Field label="Version" value={data.version} />
                  <Field label="Language" value={data.language} />
                  <Field label="Verified" value={data.is_verified ? "Yes" : "No"} />
                  <Field label="Tags" value={data.tags.length > 0 ? data.tags.join(", ") : "—"} />
                  <Field label="Created" value={new Date(data.created_at).toLocaleString()} />
                  <Field label="Updated" value={new Date(data.updated_at).toLocaleString()} />
                </dl>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Curriculum Information</CardTitle>
              </CardHeader>
              <CardContent>
                <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm sm:grid-cols-3">
                  <Field label="Curriculum Code" value={data.curriculum.curriculum_code} mono />
                  <Field label="Curriculum Name" value={data.curriculum.curriculum_name} />
                  <Field label="Authority" value={data.curriculum.curriculum_authority} />
                  <Field label="Year" value={String(data.curriculum.curriculum_year)} />
                  <Field label="Topic Code" value={data.curriculum.topic_code} mono />
                </dl>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Source</CardTitle>
              </CardHeader>
              <CardContent>
                <dl className="grid grid-cols-2 gap-x-4 gap-y-3 text-sm sm:grid-cols-3">
                  <Field label="Source" value={data.source.source ?? "—"} />
                  <Field label="Source Page" value={data.source.source_page ?? "—"} />
                  <Field label="NCDC Curriculum Code" value={data.source.curriculum_code ?? "—"} />
                  <Field label="Created By" value={data.source.created_by} />
                </dl>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Embedding & Index Status</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-wrap items-center gap-4">
                {data.is_indexed ? (
                  <Badge variant="success">
                    <CheckCircle2Icon />
                    Indexed
                  </Badge>
                ) : (
                  <Badge variant="warning">
                    <XCircleIcon />
                    Not indexed
                  </Badge>
                )}
                <span className="text-sm text-muted-foreground">
                  {data.knowledge_content_block_count} content block{data.knowledge_content_block_count === 1 ? "" : "s"},{" "}
                  {data.assessment_item_count} assessment item{data.assessment_item_count === 1 ? "" : "s"}
                </span>
              </CardContent>
            </Card>

            <EmptyState
              icon={DownloadIcon}
              title="Full content not yet exposed"
              description="Rendered Markdown, Learning Objectives, Examples, and Practice Questions require GET /api/v1/knowledge/{id}'s response contract to include the full CKO body (knowledge_content, assessment_items, competencies) — currently it returns summary metadata only. See the Raw JSON tab for everything currently returned."
            />
          </TabsContent>

          <TabsContent value="raw">
            <Card>
              <CardContent className="pt-6">
                <pre className="overflow-x-auto rounded-lg bg-muted p-4 text-xs">{JSON.stringify(data, null, 2)}</pre>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      ) : null}

      <Dialog open={editOpen} onOpenChange={setEditOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Edit Metadata</DialogTitle>
          </DialogHeader>
          <div className="flex flex-col gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="tags-input">Tags (comma-separated)</Label>
              <Input id="tags-input" value={tagsInput} onChange={(event) => setTagsInput(event.target.value)} />
            </div>
            <div className="flex items-center gap-2">
              <Checkbox id="is-verified" checked={isVerified} onCheckedChange={(checked) => setIsVerified(checked === true)} />
              <Label htmlFor="is-verified">Verified by a subject-matter expert</Label>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setEditOpen(false)}>
              Cancel
            </Button>
            <Button onClick={handleSaveEdit} loading={updateKnowledge.isPending}>
              Save
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Dialog open={deleteOpen} onOpenChange={setDeleteOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Delete this knowledge object?</DialogTitle>
          </DialogHeader>
          <p className="text-sm text-muted-foreground">
            This permanently removes it from the Knowledge Repository and, if indexed, from the vector store. This
            cannot be undone.
          </p>
          <DialogFooter>
            <Button variant="outline" onClick={() => setDeleteOpen(false)}>
              Cancel
            </Button>
            <Button variant="destructive" onClick={handleDelete} loading={deleteKnowledge.isPending}>
              Delete
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

function Field({ label, value, mono }: { label: string; value: string; mono?: boolean }) {
  return (
    <div>
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className={mono ? "font-mono text-xs" : "font-medium"}>{value}</dd>
    </div>
  );
}
