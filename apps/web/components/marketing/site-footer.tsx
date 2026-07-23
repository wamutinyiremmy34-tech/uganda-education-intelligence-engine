import Link from "next/link";
import { BookOpenIcon } from "lucide-react";

export function SiteFooter() {
  return (
    <footer className="border-t border-border/60">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:px-6 md:flex-row md:items-center md:justify-between">
        <div className="flex items-center gap-2 font-semibold">
          <BookOpenIcon className="size-5 text-primary" />
          <span>UEIE</span>
        </div>
        <p className="text-sm text-muted-foreground">
          Uganda Education Intelligence Engine — AI-powered, curriculum-aligned learning support.
        </p>
        <div className="flex items-center gap-4 text-sm text-muted-foreground">
          <Link href="/login" className="hover:text-foreground">
            Log in
          </Link>
          <Link href="/register" className="hover:text-foreground">
            Get started
          </Link>
        </div>
      </div>
      <div className="border-t border-border/60 py-4 text-center text-xs text-muted-foreground">
        © {new Date().getFullYear()} Uganda Education Intelligence Engine. Built for Ugandan learners.
      </div>
    </footer>
  );
}
