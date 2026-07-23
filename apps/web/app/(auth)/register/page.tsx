import type { Metadata } from "next";

import { RegisterForm } from "@/components/auth/register-form";

export const metadata: Metadata = { title: "Sign up — UEIE" };

export default function RegisterPage() {
  return <RegisterForm />;
}
