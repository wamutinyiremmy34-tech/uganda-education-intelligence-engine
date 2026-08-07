"use client";

import { VectorStorePanel } from "@/components/knowledge-admin/vector-store-panel";

export default function VectorStorePage() {
  return (
    <div className="mx-auto flex max-w-4xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Vector Store</h1>
        <p className="text-muted-foreground">ChromaDB configuration and live status.</p>
      </div>
      <VectorStorePanel />
    </div>
  );
}
