"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BookOpenIcon,
  DatabaseIcon,
  GraduationCapIcon,
  LayoutDashboardIcon,
  LogOutIcon,
  MenuIcon,
  MessageCircleIcon,
  SearchIcon,
  Settings2Icon,
  ShieldIcon,
  XIcon,
} from "lucide-react";

import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { cn } from "@/lib/utils";
import { ADMIN_TIER_ROLES } from "@/services/auth-service";
import { useUserStore } from "@/store/user-store";

interface NavItem {
  href: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  adminOnly?: boolean;
  superAdminOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboardIcon },
  { href: "/tutor", label: "AI Tutor", icon: MessageCircleIcon },
  { href: "/cbt", label: "Practice Tests", icon: GraduationCapIcon },
  { href: "/knowledge", label: "Knowledge Base", icon: SearchIcon },
  { href: "/admin", label: "Admin", icon: ShieldIcon, adminOnly: true },
  { href: "/admin/knowledge", label: "Knowledge Mgmt", icon: DatabaseIcon, superAdminOnly: true },
  { href: "/settings", label: "Settings", icon: Settings2Icon },
];

function initialsFor(name: string): string {
  return name
    .split(" ")
    .map((part) => part[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout, frontendRole } = useUserStore();
  const [mobileNavOpen, setMobileNavOpen] = React.useState(false);

  // "administrator" and "super_administrator" both need to see adminOnly
  // items (ADMIN_TIER_ROLES covers both); superAdminOnly items are strictly
  // for "super_administrator" accounts.
  const role = frontendRole();
  const visibleItems = NAV_ITEMS.filter((item) => {
    if (item.superAdminOnly) return role === "super_admin";
    if (item.adminOnly) return role !== null && ADMIN_TIER_ROLES.includes(role);
    return true;
  });

  const handleLogout = () => {
    void logout().finally(() => router.push("/login"));
  };

  return (
    <div className="flex min-h-screen bg-background">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 border-r border-sidebar-border bg-sidebar text-sidebar-foreground md:flex md:flex-col">
        <SidebarContent visibleItems={visibleItems} pathname={pathname} />
      </aside>

      {/* Mobile sidebar */}
      {mobileNavOpen ? (
        <div className="fixed inset-0 z-40 md:hidden">
          <button
            type="button"
            aria-label="Close navigation"
            className="absolute inset-0 bg-black/50 backdrop-blur-sm"
            onClick={() => setMobileNavOpen(false)}
          />
          <aside className="relative flex h-full w-72 flex-col bg-sidebar text-sidebar-foreground shadow-2xl">
            <div className="flex justify-end p-2">
              <Button variant="ghost" size="icon" onClick={() => setMobileNavOpen(false)} aria-label="Close menu">
                <XIcon />
              </Button>
            </div>
            <SidebarContent visibleItems={visibleItems} pathname={pathname} onNavigate={() => setMobileNavOpen(false)} />
          </aside>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 shrink-0 items-center justify-between border-b border-border bg-background/80 px-4 backdrop-blur-sm md:px-6">
          <Button
            variant="ghost"
            size="icon"
            className="md:hidden"
            onClick={() => setMobileNavOpen(true)}
            aria-label="Open menu"
          >
            <MenuIcon />
          </Button>
          <div className="hidden md:block" />
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="ghost" className="gap-2 px-2">
                  <Avatar className="size-7 ring-2 ring-primary/15">
                    <AvatarFallback className="bg-gradient-brand text-primary-foreground">
                      {user ? initialsFor(user.name) : "?"}
                    </AvatarFallback>
                  </Avatar>
                  <span className="hidden text-sm font-medium sm:inline">{user?.name ?? "Guest"}</span>
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end">
                <DropdownMenuLabel>
                  <div className="flex flex-col">
                    <span className="font-medium">{user?.name}</span>
                    <span className="text-xs font-normal text-muted-foreground">{user?.email}</span>
                  </div>
                </DropdownMenuLabel>
                <DropdownMenuSeparator />
                <DropdownMenuItem asChild>
                  <Link href="/settings">Settings</Link>
                </DropdownMenuItem>
                <DropdownMenuItem onClick={handleLogout} variant="destructive">
                  <LogOutIcon />
                  Log out
                </DropdownMenuItem>
              </DropdownMenuContent>
            </DropdownMenu>
          </div>
        </header>
        <main className="flex-1 overflow-y-auto">{children}</main>
      </div>
    </div>
  );
}

function SidebarContent({
  visibleItems,
  pathname,
  onNavigate,
}: {
  visibleItems: NavItem[];
  pathname: string;
  onNavigate?: () => void;
}) {
  return (
    <>
      <Link href="/dashboard" className="flex h-14 items-center gap-2 px-4 font-heading font-bold" onClick={onNavigate}>
        <span className="flex size-7 items-center justify-center rounded-lg bg-gradient-brand text-white shadow-glow-primary">
          <BookOpenIcon className="size-4" />
        </span>
        <span>UEIE</span>
      </Link>
      <nav className="flex flex-1 flex-col gap-1 px-2 py-2">
        {visibleItems.map((item) => {
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={onNavigate}
              className={cn(
                "relative flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium transition-colors",
                active
                  ? "bg-sidebar-accent text-sidebar-accent-foreground"
                  : "text-sidebar-foreground/70 hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
              )}
            >
              {active ? (
                <span className="absolute left-0 top-1/2 h-5 w-1 -translate-y-1/2 rounded-full bg-gradient-brand" />
              ) : null}
              <item.icon className={cn("size-4", active && "text-primary")} />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </>
  );
}
