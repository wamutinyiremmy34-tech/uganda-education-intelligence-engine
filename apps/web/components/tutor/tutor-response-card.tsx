import { BookMarkedIcon, LightbulbIcon, ListChecksIcon, TargetIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { MarkdownRenderer } from "@/components/tutor/markdown-renderer";
import type { ChatResponseData } from "@/types/api";

function confidenceLabel(confidence: number): { label: string; variant: "success" | "warning" | "secondary" } {
  if (confidence >= 0.7) return { label: "High confidence", variant: "success" };
  if (confidence >= 0.4) return { label: "Medium confidence", variant: "warning" };
  return { label: "Low confidence", variant: "secondary" };
}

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
      <h4 className="flex items-center gap-1.5 text-xs font-semibold text-muted-foreground uppercase tracking-wide">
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

export function TutorResponseCard({ response }: { response: ChatResponseData }) {
  const confidence = confidenceLabel(response.confidence);

  return (
    <div className="flex flex-col gap-4 rounded-2xl rounded-tl-md border border-border bg-card p-4 text-card-foreground shadow-soft">
      <div className="flex items-center justify-between gap-2">
        <Badge variant={confidence.variant}>{confidence.label}</Badge>
        {typeof response.metadata?.source_cko_ids === "object" &&
        Array.isArray(response.metadata.source_cko_ids) &&
        response.metadata.source_cko_ids.length > 0 ? (
          <span className="text-xs text-muted-foreground">
            Grounded in {response.metadata.source_cko_ids.length} curriculum source
            {response.metadata.source_cko_ids.length === 1 ? "" : "s"}
          </span>
        ) : null}
      </div>

      <MarkdownRenderer content={response.answer} />

      {response.key_points.length > 0 || response.examples.length > 0 || response.practice_questions.length > 0 || response.learning_outcomes.length > 0 ? (
        <div className="grid gap-4 border-t border-border pt-4 sm:grid-cols-2">
          <Section icon={ListChecksIcon} title="Key points" items={response.key_points} />
          <Section icon={LightbulbIcon} title="Examples" items={response.examples} />
          <Section icon={TargetIcon} title="Practice questions" items={response.practice_questions} />
          <Section icon={BookMarkedIcon} title="Learning outcomes" items={response.learning_outcomes} />
        </div>
      ) : null}
    </div>
  );
}
