import { Cta } from "@/components/marketing/cta";
import { Features } from "@/components/marketing/features";
import { Hero } from "@/components/marketing/hero";
import { HowItWorks } from "@/components/marketing/how-it-works";
import { SiteFooter } from "@/components/marketing/site-footer";
import { SiteHeader } from "@/components/marketing/site-header";
import { SupportedCurriculum } from "@/components/marketing/supported-curriculum";

export default function LandingPage() {
  return (
    <div
      className="flex min-h-screen flex-col bg-[color-mix(in_oklch,var(--brand-violet)_6%,var(--background))]"
    >
      <SiteHeader />
      <main className="flex-1">
        <div>
          <Hero />
        </div>
        <div>
          <Features />
        </div>
        <div>
          <SupportedCurriculum />
        </div>
        <div>
          <HowItWorks />
        </div>
        <div>
          <Cta />
        </div>
      </main>
      <SiteFooter />
    </div>
  );
}
