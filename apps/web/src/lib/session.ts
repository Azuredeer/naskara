// Hanya untuk Server Component: membaca sesi dengan meneruskan cookie ke API.
import { cookies } from "next/headers";
import { redirect } from "next/navigation";
import type { Me } from "./api";

const API_ORIGIN = process.env.API_ORIGIN ?? "http://localhost:8000";
export const SESSION_COOKIE = "usk_session";

export async function getMe(): Promise<Me | null> {
  const token = (await cookies()).get(SESSION_COOKIE)?.value;
  if (!token) return null;
  const res = await fetch(`${API_ORIGIN}/api/v1/auth/me`, {
    headers: { Cookie: `${SESSION_COOKIE}=${token}` },
    cache: "no-store",
  });
  if (res.status === 401) return null;
  if (!res.ok) throw new Error(`Gagal memuat sesi (HTTP ${res.status})`);
  return res.json();
}

export async function requireMe(): Promise<Me> {
  const me = await getMe();
  if (!me) redirect("/login");
  if (me.user.must_change_password) redirect("/change-password"); // setelah reset oleh admin
  return me;
}
