import Link from "next/link";
import { BookOpenIcon } from "lucide-react";

export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div
      className="relative flex min-h-dvh w-full flex-col items-center justify-center gap-8 overflow-hidden bg-slate-950 bg-cover bg-center bg-fixed px-4 py-12"
      style={{ backgroundImage: "url(/hero-bg.png)" }}
    >
      <div
        aria-hidden
        className="pointer-events-none absolute inset-0 bg-gradient-to-b from-slate-950/80 via-slate-950/55 to-slate-950/85"
      />
      <Link href="/" className="relative flex items-center gap-2 text-base font-semibold text-white">
        <BookOpenIcon className="size-5 text-primary" />
        UEIE
      </Link>
      <div className="relative mx-auto w-full max-w-sm">{children}</div>
    </div>
  );
}
