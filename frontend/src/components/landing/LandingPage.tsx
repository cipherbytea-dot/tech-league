import { LandingBoundary } from "@/components/landing/LandingBoundary";
import { LandingChecks } from "@/components/landing/LandingChecks";
import { LandingFooter } from "@/components/landing/LandingFooter";
import { LandingHeader } from "@/components/landing/LandingHeader";
import { LandingHero } from "@/components/landing/LandingHero";
import { LandingWorkflow } from "@/components/landing/LandingWorkflow";

export function LandingPage() {
  return (
    <div className="landing-swiss min-h-screen bg-landing-ground font-landing text-landing-ink">
      <a
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-50 focus:bg-landing-accent focus:px-4 focus:py-3 focus:text-[13px] focus:font-bold focus:text-white"
        href="#main-content"
      >
        Lewati ke konten
      </a>
      <LandingHeader />
      <main
        className="mx-auto max-w-[1440px] border-x border-landing-ink/15 bg-landing-ground"
        id="main-content"
      >
        <LandingHero />
        <LandingChecks />
        <LandingWorkflow />
        <LandingBoundary />
      </main>
      <LandingFooter />
    </div>
  );
}
