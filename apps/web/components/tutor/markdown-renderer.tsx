"use client";

import * as React from "react";
import { ImageIcon } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

import { cn } from "@/lib/utils";

/**
 * Renders tutor-answer markdown: GFM tables, code blocks (as plain
 * `<pre><code>` — no syntax-highlighting dependency, kept lightweight),
 * and an explicit placeholder box for images (the backend's answers are
 * text-only today; no image asset pipeline exists yet — see the task
 * brief's own "Images placeholder" requirement).
 */
export function MarkdownRenderer({ content, className }: { content: string; className?: string }) {
  return (
    <div
      className={cn(
        "prose prose-sm dark:prose-invert max-w-none",
        "prose-pre:rounded-xl prose-pre:border prose-pre:border-border prose-pre:bg-muted prose-pre:font-mono prose-pre:text-foreground",
        "prose-code:font-mono prose-code:before:content-none prose-code:after:content-none",
        "prose-a:text-primary",
        className,
      )}
    >
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          img: ({ alt }) => (
            <span className="my-2 flex flex-col items-center gap-2 rounded-md border border-dashed border-border bg-muted/50 p-6 text-muted-foreground">
              <ImageIcon className="size-6" />
              <span className="text-xs">{alt || "Image not available"}</span>
            </span>
          ),
          a: ({ href, children }) => (
            <a href={href} target="_blank" rel="noopener noreferrer" className="text-primary underline underline-offset-2">
              {children}
            </a>
          ),
        }}
      >
        {content}
      </ReactMarkdown>
    </div>
  );
}
