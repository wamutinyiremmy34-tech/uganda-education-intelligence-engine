"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BarChart3Icon,
  BoxesIcon,
  FlaskConicalIcon,
  HistoryIcon,
  LayoutDashboardIcon,
  LibraryIcon,
  SlidersHorizontalIcon,
  UploadCloudIcon,
} from "lucide-react";

import { cn } from "@/lib/utils";

interface KnowledgeNavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
}

const KNOWLEDGE_NAV_ITEMS: KnowledgeNavItem[] = [
  { href: "/admin/knowledge", label: "Dashboard", icon: LayoutDashboardIcon },
  { href: "/admin/knowledge/library", label: "Knowledge Library", icon: LibraryIcon },
  { href: "/admin/knowledge/import", label: "Bulk Import", icon: UploadCloudIcon },
  { href: "/admin/knowledge/history", label: "Import History", icon: HistoryIcon },
  { href: "/admin/knowledge/playground", label: "Retrieval Playground", icon: FlaskConicalIcon },
  { href: "/admin/knowledge/vector-store", label: "Vector Store", icon: BoxesIcon },
  { href: "/admin/knowledge/analytics", label: "Analytics", icon: BarChart3Icon },
  { href: "/admin/knowledge/settings", label: "Settings", icon: SlidersHorizontalIcon },
];

function isActive(pathname: string, href: string): boolean {
  if (href === "/admin/knowledge") return pathname === href;
  return pathname === href || pathname.startsWith(`${href}/`);
}

/**
 * Section-local secondary navigation for the Knowledge Management area,
 * nested inside the global `AppShell` (header/user-menu/theme-toggle stay
 * global, not duplicated here). No precedent for a section-local nav
 * existed elsewhere in the app — this establishes the pattern: a left
 * sub-sidebar on desktop, a horizontal scrollable pill row on mobile
 * (rather than a second overlay drawer stacked on AppShell's own mobile
 * drawer, which would be confusing to navigate).
 */
export function KnowledgeAdminShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();

  return (
    <div className="flex flex-1 flex-col md:flex-row">
      {/* Desktop sub-sidebar */}
      <aside className="hidden w-56 shrink-0 border-r border-border bg-muted/30 md:block">
        <nav className="sticky top-14 flex flex-col gap-1 p-3">
          {KNOWLEDGE_NAV_ITEMS.map((item) => {
            const active = isActive(pathname, item.href);
            return (
              <Link
                key={item.href}
                href={item.href}
                className={cn(
                  "flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
                  active
                    ? "bg-primary/10 text-primary"
                    : "text-muted-foreground hover:bg-muted hover:text-foreground",
                )}
                aria-current={active ? "page" : undefined}
              >
                <item.icon className="size-4 shrink-0" />
                {item.label}
              </Link>
            );
          })}
        </nav>
      </aside>

      {/* Mobile sub-nav: horizontal scrollable pills */}
      <nav
        aria-label="Knowledge Management sections"
        className="flex gap-2 overflow-x-auto border-b border-border bg-muted/30 p-3 md:hidden"
      >
        {KNOWLEDGE_NAV_ITEMS.map((item) => {
          const active = isActive(pathname, item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={cn(
                "flex shrink-0 items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium whitespace-nowrap transition-colors",
                active
                  ? "border-primary/30 bg-primary/10 text-primary"
                  : "border-border text-muted-foreground hover:bg-muted hover:text-foreground",
              )}
              aria-current={active ? "page" : undefined}
            >
              <item.icon className="size-3.5" />
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="min-w-0 flex-1">{children}</div>
    </div>
  );
}
