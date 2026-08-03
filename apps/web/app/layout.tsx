import type { Metadata } from "next";
import { Inter, JetBrains_Mono, Plus_Jakarta_Sans } from "next/font/google";

import { ApiClientProvider } from "@/components/layout/api-client-provider";
import { QueryProvider } from "@/components/layout/query-provider";
import { ThemeProvider } from "@/components/layout/theme-provider";
import { Toaster } from "@/components/ui/sonner";

import "./globals.css";

// next/font automatically self-hosts these fonts — no runtime request to
// fonts.googleapis.com.  `display: swap` keeps text visible during font
// load so a slow connection never shows a blank page.
// `preload: true` (the default) injects <link rel="preload"> into the <head>
// so the browser fetches them in parallel with the HTML, not after JS runs.
const fontSans = Inter({
  subsets: ["latin"],
  variable: "--font-sans",
  display: "swap",
  preload: true,
  fallback: ["system-ui", "arial"],
});
const fontHeading = Plus_Jakarta_Sans({
  subsets: ["latin"],
  variable: "--font-heading",
  display: "swap",
  preload: true,
  fallback: ["system-ui", "arial"],
  // Only load the weights we actually use — avoids fetching the full family.
  weight: ["400", "600", "700", "800"],
});
const fontMono = JetBrains_Mono({
  subsets: ["latin"],
  variable: "--font-mono",
  display: "swap",
  // Mono is only used in code blocks — don't preload eagerly on every page.
  preload: false,
  fallback: ["ui-monospace", "monospace"],
  weight: ["400", "500"],
});

export const metadata: Metadata = {
  title: "UEIE — Uganda Education Intelligence Engine",
  description:
    "AI-powered, curriculum-aligned tutoring, practice tests, and knowledge search for Ugandan learners.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        {/* Pre-resolve DNS for the backend API and HuggingFace inference so
            the first API call doesn't wait for DNS lookup.              */}
        <link rel="dns-prefetch" href="//localhost" />
        <link rel="dns-prefetch" href="//router.huggingface.co" />
        {/* Preconnect to the backend origin — establishes TCP+TLS early.
            Only makes sense in production where the origin is known.    */}
        {process.env.NEXT_PUBLIC_API_BASE_URL &&
          !process.env.NEXT_PUBLIC_API_BASE_URL.startsWith("http://localhost") ? (
          <link
            rel="preconnect"
            href={new URL(process.env.NEXT_PUBLIC_API_BASE_URL).origin}
            crossOrigin="anonymous"
          />
        ) : null}
      </head>
      <body
        className={`${fontSans.variable} ${fontHeading.variable} ${fontMono.variable} font-sans antialiased`}
      >
        <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
          <QueryProvider>
            <ApiClientProvider>
              {children}
            </ApiClientProvider>
            <Toaster position="top-right" richColors closeButton />
          </QueryProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
