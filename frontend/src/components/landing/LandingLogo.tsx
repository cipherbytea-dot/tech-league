import { TelisikLogo } from "@/components/brand/TelisikLogo";

interface LandingLogoProps {
  className?: string;
}

export function LandingLogo({ className }: LandingLogoProps) {
  return <TelisikLogo className={className} />;
}
