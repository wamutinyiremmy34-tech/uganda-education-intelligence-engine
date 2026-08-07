import { Badge } from "@/components/ui/badge";
import type { AcquisitionJobData } from "@/types/api";

/**
 * There is no distinct "failed" lifecycle status on the backend
 * (`LifecycleState` has no FAILED member) — a failed job simply stops
 * partway through the pipeline with a populated `errors` list, at
 * whatever status it reached. `errors.length > 0` is therefore the only
 * reliable failure signal; used consistently everywhere a job's outcome
 * needs to be shown at a glance (Dashboard's recent activity, Import
 * History table).
 */
export function jobHasFailed(job: Pick<AcquisitionJobData, "errors">): boolean {
  return job.errors.length > 0;
}

const SUCCESS_STATUSES = new Set(["embedded", "published"]);

export function JobStatusBadge({ job }: { job: Pick<AcquisitionJobData, "status" | "errors"> }) {
  if (jobHasFailed(job)) {
    return (
      <Badge variant="destructive" className="capitalize">
        Failed
      </Badge>
    );
  }
  if (SUCCESS_STATUSES.has(job.status)) {
    return (
      <Badge variant="success" className="capitalize">
        {job.status}
      </Badge>
    );
  }
  return (
    <Badge variant="secondary" className="capitalize">
      {job.status.replace(/_/g, " ")}
    </Badge>
  );
}
