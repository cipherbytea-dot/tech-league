import type { Metadata } from "next";

import { RegisterView } from "@/components/auth/RegisterView";

export const metadata: Metadata = {
  title: "Buat Akun",
};

export default function RegisterPage() {
  return <RegisterView />;
}
