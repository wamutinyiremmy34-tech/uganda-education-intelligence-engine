"use client";

import Link from "next/link";
import { DatabaseIcon, GraduationCapIcon, MessageCircleIcon, SearchIcon, UploadCloudIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { ADMIN_TIER_ROLES } from "@/services/auth-service";
import { useUserStore } from "@/store/user-store";

export function QuickActions() {
  const frontendRole = useUserStore((state) => state.frontendRole);
  const role = frontendRole();

  return (
    <div className="flex flex-wrap gap-3">
      <Button asChild>
        <Link href="/tutor">
          <MessageCircleIcon />
          Ask the AI tutor
        </Link>
      </Button>
      <Button variant="outline" asChild>
        <Link href="/cbt">
          <GraduationCapIcon />
          Generate a practice test
        </Link>
      </Button>
      <Button variant="outline" asChild>
        <Link href="/knowledge">
          <SearchIcon />
          Search knowledge base
        </Link>
      </Button>
      {role !== null && ADMIN_TIER_ROLES.includes(role) ? (
        <Button variant="outline" asChild>
          <Link href="/admin">
            <UploadCloudIcon />
            Upload a document
          </Link>
        </Button>
      ) : null}
      {role === "super_admin" ? (
        <Button variant="outline" asChild>
          <Link href="/admin/knowledge">
            <DatabaseIcon />
            Manage knowledge base
          </Link>
        </Button>
      ) : null}
    </div>
  );
}
