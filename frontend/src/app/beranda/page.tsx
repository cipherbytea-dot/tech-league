import type { Metadata } from "next";

import { HomeView } from "@/components/home/HomeView";

export const metadata: Metadata = {
  title: "Beranda",
};

interface HomePageProps {
  searchParams: Promise<{ dihapus?: string }>;
}

export default async function HomePage({ searchParams }: HomePageProps) {
  const demo = process.env.NEXT_PUBLIC_TRACKING_DEMO === "1";
  const params = await searchParams;

  return <HomeView deletedNotice={params.dihapus === "1"} demo={demo} />;
}
