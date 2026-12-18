import type { Metadata } from "next";

import { LoginView } from "@/components/auth/LoginView";

export const metadata: Metadata = {
  title: "Masuk",
};

interface LoginPageProps {
  searchParams: Promise<{ next?: string; reset?: string }>;
}

export default async function LoginPage({ searchParams }: LoginPageProps) {
  const params = await searchParams;
  return (
    <LoginView next={params.next ?? null} reset={params.reset === "1"} />
  );
}
