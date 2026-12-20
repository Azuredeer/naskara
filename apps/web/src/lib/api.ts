// Klien API untuk Client Component. Request lewat rewrite /api/* (same-origin).

export type Role = {
  id: string;
  role: "student" | "reviewer" | "template_admin" | "template_approver" | "super_admin";
  scope_type: "global" | "university" | "faculty" | "study_program";
  scope_id: string | null;
  granted_at: string;
};

export type User = {
  id: string;
  email: string;
  display_name: string;
  student_id: string | null;
  study_program_id: string | null;
  status: "pending" | "active" | "disabled";
  created_at: string;
  last_login_at: string | null;
  must_change_password: boolean;
  google_linked?: boolean;
  has_password?: boolean;
};

export type Me = { user: User; roles: Role[] };

export type ApiErrorBody = { code: string; message: string; details: unknown };

export class ApiError extends Error {
  constructor(
    public status: number,
    public body: ApiErrorBody,
  ) {
    super(body.message);
  }
}

const CSRF_COOKIE = "usk_csrf";
const UNSAFE = new Set(["POST", "PUT", "PATCH", "DELETE"]);

function readCookie(name: string): string | undefined {
  return document.cookie
    .split("; ")
    .find((c) => c.startsWith(`${name}=`))
    ?.slice(name.length + 1);
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const method = (init.method ?? "GET").toUpperCase();
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) headers.set("Content-Type", "application/json");
  const csrf = readCookie(CSRF_COOKIE);
  if (UNSAFE.has(method) && csrf) headers.set("X-CSRF-Token", decodeURIComponent(csrf));

  // no-store: data API tidak boleh disajikan dari cache browser (mis. setelah unggah lalu muat ulang).
  const res = await fetch(`/api/v1${path}`, { cache: "no-store", ...init, method, headers, credentials: "same-origin" });
  if (res.status === 204) return undefined as T;
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    // Password sementara dari admin harus diganti dulu (API menolak endpoint lain).
    if (res.status === 403 && data?.error?.code === "password_change_required" && window.location.pathname !== "/change-password") {
      // Modul non-React (tanpa router); navigasi penuh juga membuang cache halaman sesi sebelumnya.
      // eslint-disable-next-line @next/next/no-location-assign-relative-destination
      window.location.assign("/change-password");
    }
    throw new ApiError(res.status, data?.error ?? { code: "network_error", message: "Server tidak merespons.", details: null });
  }
  return data as T;
}

export const ROLE_LABELS: Record<Role["role"], string> = {
  student: "Mahasiswa",
  reviewer: "Reviewer",
  template_admin: "Admin Template",
  template_approver: "Approver Template",
  super_admin: "Super Admin",
};
