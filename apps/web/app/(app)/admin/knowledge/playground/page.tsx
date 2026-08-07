"use client";

import { RetrievalPlayground } from "@/components/knowledge-admin/retrieval-playground";

export default function RetrievalPlaygroundPage() {
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Retrieval Playground</h1>
        <p className="text-muted-foreground">
          Inspect exactly what the RAG pipeline returns before the LLM generates an answer.
        </p>
      </div>
      <RetrievalPlayground />
    </div>
  );
}
