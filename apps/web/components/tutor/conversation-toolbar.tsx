"use client";

import * as React from "react";
import { DownloadIcon, Trash2Icon } from "lucide-react";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import type { ConversationTurn } from "@/types/api";

function toMarkdown(turns: ConversationTurn[]): string {
  const lines: string[] = ["# UEIE Tutor Conversation", ""];
  for (const turn of turns) {
    if (turn.role === "student") {
      lines.push(`## Student`, "", turn.text, "");
    } else if (turn.response) {
      lines.push(`## Tutor`, "", turn.response.answer, "");
      if (turn.response.key_points.length > 0) {
        lines.push("**Key points:**", ...turn.response.key_points.map((p) => `- ${p}`), "");
      }
      if (turn.response.examples.length > 0) {
        lines.push("**Examples:**", ...turn.response.examples.map((p) => `- ${p}`), "");
      }
      if (turn.response.practice_questions.length > 0) {
        lines.push("**Practice questions:**", ...turn.response.practice_questions.map((p) => `- ${p}`), "");
      }
      if (turn.response.learning_outcomes.length > 0) {
        lines.push("**Learning outcomes:**", ...turn.response.learning_outcomes.map((p) => `- ${p}`), "");
      }
    }
  }
  return lines.join("\n");
}

export function ConversationToolbar({ turns, onClear }: { turns: ConversationTurn[]; onClear: () => void }) {
  const [confirmOpen, setConfirmOpen] = React.useState(false);

  const handleExport = () => {
    const markdown = toMarkdown(turns);
    const blob = new Blob([markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `ueie-conversation-${new Date().toISOString().slice(0, 10)}.md`;
    link.click();
    URL.revokeObjectURL(url);
    toast.success("Conversation exported");
  };

  return (
    <div className="flex items-center gap-2">
      <Button variant="outline" size="sm" onClick={handleExport} disabled={turns.length === 0}>
        <DownloadIcon />
        Export
      </Button>
      <Dialog open={confirmOpen} onOpenChange={setConfirmOpen}>
        <DialogTrigger asChild>
          <Button variant="outline" size="sm" disabled={turns.length === 0}>
            <Trash2Icon />
            Clear
          </Button>
        </DialogTrigger>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Clear conversation?</DialogTitle>
            <DialogDescription>This removes every message in this conversation. This can&apos;t be undone.</DialogDescription>
          </DialogHeader>
          <DialogFooter>
            <Button variant="outline" onClick={() => setConfirmOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={() => {
                onClear();
                setConfirmOpen(false);
              }}
            >
              Clear conversation
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
