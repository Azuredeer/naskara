import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";

// Pemeriksaan optimistis saja (cookie ada/tidak). Validasi sesi sesungguhnya dilakukan API.
export function proxy(request: NextRequest) {
  if (!request.cookies.has("usk_session")) {
    const url = new URL("/login", request.url);
    url.searchParams.set("next", request.nextUrl.pathname + request.nextUrl.search);  // mis. /dashboard?template=…
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/account", "/change-password", "/dashboard/:path*", "/admin/:path*", "/documents/:path*", "/references/:path*"],
};
