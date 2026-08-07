import { SettingsPanel } from "@/components/knowledge-admin/settings-panel";

export default function KnowledgeSettingsPage() {
  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6 px-4 py-6 sm:px-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Settings</h1>
        <p className="text-muted-foreground">Import limits, duplicate detection, and rate limits.</p>
      </div>
      <SettingsPanel />
    </div>
  );
}
