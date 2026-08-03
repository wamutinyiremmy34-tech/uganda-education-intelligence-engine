import {
  BookMarkedIcon,
  BookOpenIcon,
  LightbulbIcon,
  ListChecksIcon,
  TargetIcon,
} from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { MarkdownRenderer } from "@/components/tutor/markdown-renderer";
import type { ChatResponseData, CurriculumSourceData } from "@/types/api";

// ── Confidence badge ────────────────────────────────────────────────────────

function confidenceLabel(confidence: number): {
  label: string;
  variant: "success" | "warning" | "secondary";
} {
  if (confidence >= 0.7) return { label: "High confidence", variant: "success" };
  if (confidence >= 0.4) return { label: "Medium confidence", variant: "warning" };
  return { label: "Low confidence", variant: "secondary" };
}

// ── Generic string-list section (key points, examples, etc.) ───────────────

function Section({
  icon: Icon,
  title,
  items,
}: {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  items: string[];
}) {
  if (items.length === 0) return null;
  return (
    <div className="flex flex-col gap-1.5">
      <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        <Icon className="size-3.5" />
        {title}
      </h4>
      <ul className="flex list-disc flex-col gap-1 pl-5 text-sm">
        {items.map((item, index) => (
          <li key={index}>{item}</li>
        ))}
      </ul>
    </div>
  );
}

// ── Curriculum sources panel ────────────────────────────────────────────────

function SourcesPanel({ sources }: { sources: CurriculumSourceData[] }) {
  if (sources.length === 0) return null;

  return (
    <div className="flex flex-col gap-2 border-t border-border pt-4">
      <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        <BookOpenIcon className="size-3.5" />
        Curriculum sources ({sources.length})
      </h4>
      <ul className="flex flex-col gap-2">
        {sources.map((source) => (
          <li
            key={source.cko_id}
            className="rounded-lg border border-border bg-muted/40 px-3 py-2 text-xs"
          >
            <div className="flex items-center justify-between gap-2">
              <span className="font-medium capitalize">{source.topic}</span>
              <span className="shrink-0 text-muted-foreground">
                {source.subject} · {source.grade} · {Math.round(source.score * 100)}%
              </span>
            </div>
            {source.text_preview && (
              <p className="mt-1 line-clamp-2 text-muted-foreground">{source.text_preview}</p>
            )}
          </li>
        ))}
      </ul>
    </div>
  );
}

// ── Main card ───────────────────────────────────────────────────────────────

export function TutorResponseCard({ response }: { response: ChatResponseData }) {
  const confidence = confidenceLabel(response.confidence);
  const hasSections =
    response.key_points.length > 0 ||
    response.examples.length > 0 ||
    response.practice_questions.length > 0 ||
    response.learning_outcomes.length > 0;

  return (
    <div className="flex flex-col gap-4 rounded-2xl rounded-tl-md border border-border bg-card p-4 text-card-foreground shadow-soft">
      {/* Header row: confidence badge + sources count */}
      <div className="flex items-center justify-between gap-2">
        <Badge variant={confidence.variant}>{confidence.label}</Badge>
        {response.sources.length > 0 && (
          <span className="text-xs text-muted-foreground">
            Grounded in {response.sources.length} curriculum source
            {response.sources.length === 1 ? "" : "s"}
          </span>
        )}
      </div>

      {/* Answer — rendered as Markdown */}
      <MarkdownRenderer content={response.answer} />

      {/* Structured sections: key points, examples, practice Qs, outcomes */}
      {hasSections && (
        <div className="grid gap-4 border-t border-border pt-4 sm:grid-cols-2">
          <Section icon={ListChecksIcon} title="Key points" items={response.key_points} />
          <Section icon={LightbulbIcon} title="Examples" items={response.examples} />
          <Section icon={TargetIcon} title="Practice questions" items={response.practice_questions} />
          <Section icon={BookMarkedIcon} title="Learning outcomes" items={response.learning_outcomes} />
        </div>
      )}

      {/* Curriculum sources panel */}
      <SourcesPanel sources={response.sources} />
    </div>
  );
}
