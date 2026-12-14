import type { Metadata } from "next";

import { HomeView } from "@/components/home/HomeView";

export const metadata: Metadata = {
  title: "Beranda",
};

export default function HomePage() {
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";

  return <HomeView demo={demo} />;
}
