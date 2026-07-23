import { AlertTriangleIcon, RotateCcwIcon } from "lucide-react";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import { TutorResponseCard } from "@/components/tutor/tutor-response-card";
import type { ConversationTurn } from "@/types/api";

export function ChatMessage({ turn, onRetry }: { turn: ConversationTurn; onRetry?: (turnId: string) => void }) {
  if (turn.role === "student") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] rounded-2xl rounded-tr-md bg-gradient-brand px-4 py-2.5 text-sm text-primary-foreground shadow-soft sm:max-w-[70%]">
          {turn.text}
        </div>
      </div>
    );
  }

  return (
    <div className="flex gap-3">
      <Avatar className="mt-1 size-8 shrink-0 ring-2 ring-primary/15">
        <AvatarFallback className="bg-gradient-brand text-white">AI</AvatarFallback>
      </Avatar>
      <div className="min-w-0 flex-1">
        {turn.isError ? (
          <div className="flex flex-col gap-3 rounded-2xl border border-destructive/30 bg-destructive/5 p-4">
            <div className="flex items-center gap-2 text-sm text-destructive">
              <AlertTriangleIcon className="size-4" />
              {turn.text}
            </div>
            {onRetry ? (
              <Button variant="outline" size="sm" className="w-fit" onClick={() => onRetry(turn.id)}>
                <RotateCcwIcon />
                Retry
              </Button>
            ) : null}
          </div>
        ) : turn.response ? (
          <TutorResponseCard response={turn.response} />
        ) : null}
      </div>
    </div>
  );
}
