import type { Metadata } from "next";
import { UsersAdmin } from "@/components/admin/users-admin";

export const metadata: Metadata = { title: "Pengguna & peran" };

export default function Page() {
  return <UsersAdmin />;
}
