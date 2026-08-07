"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3Icon, CopyIcon, DatabaseIcon, HardDriveIcon, PercentIcon } from "lucide-react";

import { StatCard } from "@/components/knowledge-admin/stat-card";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState } from "@/components/ui/empty-state";
import { Skeleton } from "@/components/ui/skeleton";
import { useKnowledgeAnalytics } from "@/hooks/use-knowledge-admin";
import { CKO_STATUS_LABELS, SUBJECT_AREA_LABELS } from "@/types/curriculum";

const CHART_COLORS = ["var(--primary)", "var(--success)", "var(--warning)", "var(--destructive)", "var(--secondary)"];

function toChartData(distribution: Record<string, number>, labels?: Record<string, string>) {
  return Object.entries(distribution).map(([key, count]) => ({ name: labels?.[key] ?? key, count }));
}

function formatBytes(bytes: number | null): string {
  if (bytes === null) return "—";
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  if (bytes < 1024 * 1024 * 1024) return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  return `${(bytes / (1024 * 1024 * 1024)).toFixed(2)} GB`;
}

export function AnalyticsPanel() {
  const { data: analytics, isLoading, isError } = useKnowledgeAnalytics();

  if (isLoading) {
    return (
      <div className="grid gap-4 sm:grid-cols-2">
        <Skeleton className="h-72 rounded-xl" />
        <Skeleton className="h-72 rounded-xl" />
      </div>
    );
  }

  if (isError || !analytics) {
    return (
      <EmptyState
        icon={BarChart3Icon}
        title="Analytics unreachable"
        description="Could not load GET /api/v1/knowledge/analytics — charts require it."
      />
    );
  }

  const subjectData = toChartData(analytics.subjects_distribution, SUBJECT_AREA_LABELS as Record<string, string>);
  const gradeData = toChartData(analytics.grades_distribution);
  const topicData = toChartData(analytics.topics_distribution);
  const typeData = toChartData(analytics.knowledge_types_distribution, CKO_STATUS_LABELS as Record<string, string>);

  return (
    <div className="flex flex-col gap-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Total CKOs" icon={DatabaseIcon} value={analytics.total_ckos} />
        <StatCard
          label="Embedding Success Rate"
          icon={PercentIcon}
          value={analytics.embedding_success_rate !== null ? `${Math.round(analytics.embedding_success_rate * 100)}%` : "—"}
          hint={analytics.embedding_success_rate === null ? "Repository is empty" : undefined}
        />
        <StatCard
          label="Duplicate Rate"
          icon={CopyIcon}
          value={analytics.duplicate_rate !== null ? `${Math.round(analytics.duplicate_rate * 100)}%` : "—"}
          hint={analytics.duplicate_rate === null ? "No bulk-import runs recorded yet" : "Across every persisted bulk-import run"}
        />
        <StatCard label="Repository Size" icon={HardDriveIcon} value={formatBytes(analytics.repository_size_bytes)} />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Knowledge Growth</CardTitle>
            <CardDescription>Cumulative CKO count, last 30 days</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={analytics.knowledge_growth}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="date" stroke="var(--muted-foreground)" fontSize={10} tickFormatter={(d: string) => d.slice(5)} />
                <YAxis stroke="var(--muted-foreground)" fontSize={12} allowDecimals={false} />
                <RechartsTooltip />
                <Line type="monotone" dataKey="count" stroke="var(--primary)" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Imports Per Day</CardTitle>
            <CardDescription>Bulk-import runs, last 30 days</CardDescription>
          </CardHeader>
          <CardContent>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={analytics.imports_per_day}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis dataKey="date" stroke="var(--muted-foreground)" fontSize={10} tickFormatter={(d: string) => d.slice(5)} />
                <YAxis stroke="var(--muted-foreground)" fontSize={12} allowDecimals={false} />
                <RechartsTooltip />
                <Bar dataKey="count" fill="var(--primary)" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Subjects Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            {subjectData.length === 0 ? (
              <EmptyState icon={BarChart3Icon} title="No data yet" description="Import knowledge to see this chart." />
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                  <Pie data={subjectData} dataKey="count" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                    {subjectData.map((entry, index) => (
                      <Cell key={entry.name} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <RechartsTooltip />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Grades Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            {gradeData.length === 0 ? (
              <EmptyState icon={BarChart3Icon} title="No data yet" description="Import knowledge to see this chart." />
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={gradeData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis dataKey="name" stroke="var(--muted-foreground)" fontSize={12} />
                  <YAxis stroke="var(--muted-foreground)" fontSize={12} allowDecimals={false} />
                  <RechartsTooltip />
                  <Bar dataKey="count" fill="var(--primary)" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Topics Distribution</CardTitle>
          </CardHeader>
          <CardContent>
            {topicData.length === 0 ? (
              <EmptyState icon={BarChart3Icon} title="No data yet" description="Import knowledge to see this chart." />
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={topicData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                  <XAxis type="number" stroke="var(--muted-foreground)" fontSize={12} allowDecimals={false} />
                  <YAxis type="category" dataKey="name" stroke="var(--muted-foreground)" fontSize={11} width={120} />
                  <RechartsTooltip />
                  <Bar dataKey="count" fill="var(--secondary)" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Knowledge Types</CardTitle>
            <CardDescription>Grouped by CKO status — the closest concept to a knowledge-type taxonomy this platform has</CardDescription>
          </CardHeader>
          <CardContent>
            {typeData.length === 0 ? (
              <EmptyState icon={BarChart3Icon} title="No data yet" description="Import knowledge to see this chart." />
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <PieChart>
                  <Pie data={typeData} dataKey="count" nameKey="name" cx="50%" cy="50%" outerRadius={90} label>
                    {typeData.map((entry, index) => (
                      <Cell key={entry.name} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <RechartsTooltip />
                </PieChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Not yet available</CardTitle>
          <CardDescription>
            No retrieval-event log exists in this platform — which CKOs are returned by search, at what score, or
            how often, is not persisted anywhere.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {["Average Retrieval Count", "Average Retrieval Confidence"].map((label) => (
            <div key={label} className="rounded-lg border border-dashed border-border p-3 text-center text-xs text-muted-foreground">
              {label}
            </div>
          ))}
        </CardContent>
      </Card>
    </div>
  );
}
