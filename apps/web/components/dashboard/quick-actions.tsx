"use client";

import Link from "next/link";
import { GraduationCapIcon, MessageCircleIcon, SearchIcon, UploadCloudIcon } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useUserStore } from "@/store/user-store";
import { toFrontendRole } from "@/services/auth-service";

export function QuickActions() {
  const role = useUserStore((state) => state.user?.role);
  const frontendRole = role ? toFrontendRole(role) : undefined;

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
      {frontendRole === "admin" ? (
        <Button variant="outline" asChild>
          <Link href="/admin">
            <UploadCloudIcon />
            Upload a document
          </Link>
        </Button>
      ) : null}
    </div>
  );
}
