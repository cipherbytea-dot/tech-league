import { LandingBoundary } from "@/components/landing/LandingBoundary";
import { LandingChecks } from "@/components/landing/LandingChecks";
import { LandingFooter } from "@/components/landing/LandingFooter";
import { LandingHeader } from "@/components/landing/LandingHeader";
import { LandingHero } from "@/components/landing/LandingHero";
import { LandingWorkflow } from "@/components/landing/LandingWorkflow";

export function LandingPage() {
  return (
    <div className="landing-redesign min-h-screen bg-landing-paper font-landing text-landing-ink">
      <a
        className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded-md focus:bg-landing-cobalt focus:px-4 focus:py-3 focus:text-sm focus:font-semibold focus:text-white"
        href="#main-content"
      >
        Lewati ke konten
      </a>
      <LandingHeader />
      <main id="main-content">
        <LandingHero />
        <LandingChecks />
        <LandingWorkflow />
        <LandingBoundary />
      </main>
      <LandingFooter />
    </div>
  );
}
