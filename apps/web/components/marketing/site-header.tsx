"use client";

import Link from "next/link";
import { BookOpenIcon, MenuIcon, XIcon } from "lucide-react";
import * as React from "react";

import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/layout/theme-toggle";

const NAV_LINKS = [
  { href: "#features", label: "Features" },
  { href: "#curriculum", label: "Curriculum" },
  { href: "#how-it-works", label: "How it works" },
];

export function SiteHeader() {
  const [open, setOpen] = React.useState(false);
  const [offset, setOffset] = React.useState(0);
  const headerRef = React.useRef<HTMLElement>(null);
  const lastScrollY = React.useRef(0);
  const ticking = React.useRef(false);

  React.useEffect(() => {
    lastScrollY.current = window.scrollY;

    const handleScroll = () => {
      if (ticking.current) return;
      ticking.current = true;

      window.requestAnimationFrame(() => {
        const currentScrollY = Math.max(0, window.scrollY);
        const delta = currentScrollY - lastScrollY.current;
        const maxOffset = headerRef.current?.offsetHeight ?? 0;

        // Slides the header up/down by exactly how much was scrolled — not
        // a snap toggle — clamped between fully visible (0) and fully
        // hidden (its own height).
        setOffset((previous) => Math.min(maxOffset, Math.max(0, previous + delta)));

        lastScrollY.current = currentScrollY;
        ticking.current = false;
      });
    };

    window.addEventListener("scroll", handleScroll, { passive: true });
    return () => window.removeEventListener("scroll", handleScroll);
  }, []);

  return (
    <header
      ref={headerRef}
      className="sticky top-0 z-40 border-b border-border/60 bg-[color-mix(in_oklch,color-mix(in_oklch,var(--brand-violet)_6%,var(--background))_80%,transparent)] backdrop-blur"
      style={{ transform: `translateY(-${offset}px)` }}
    >
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2 font-semibold">
          <BookOpenIcon className="size-6 text-primary" />
          <span>UEIE</span>
        </Link>

        <nav className="hidden items-center gap-6 text-sm font-medium text-muted-foreground md:flex">
          {NAV_LINKS.map((link) => (
            <a key={link.href} href={link.href} className="transition-colors hover:text-foreground">
              {link.label}
            </a>
          ))}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          <ThemeToggle />
          <Button variant="ghost" asChild>
            <Link href="/login">Log in</Link>
          </Button>
          <Button asChild>
            <Link href="/register">Get started</Link>
          </Button>
        </div>

        <Button variant="ghost" size="icon" className="md:hidden" onClick={() => setOpen((v) => !v)} aria-label="Toggle menu">
          {open ? <XIcon /> : <MenuIcon />}
        </Button>
      </div>

      {open ? (
        <div className="border-t border-border/60 px-4 pb-4 md:hidden">
          <nav className="flex flex-col gap-3 pt-3 text-sm font-medium">
            {NAV_LINKS.map((link) => (
              <a key={link.href} href={link.href} onClick={() => setOpen(false)} className="text-muted-foreground">
                {link.label}
              </a>
            ))}
          </nav>
          <div className="mt-4 flex items-center gap-2">
            <Button variant="outline" asChild className="flex-1">
              <Link href="/login">Log in</Link>
            </Button>
            <Button asChild className="flex-1">
              <Link href="/register">Get started</Link>
            </Button>
          </div>
        </div>
      ) : null}
    </header>
  );
}
