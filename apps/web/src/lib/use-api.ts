"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError, api } from "./api";

export type ApiState<T> = {
  data: T | undefined;
  error: ApiError | Error | undefined;
  loading: boolean;
  reload: () => void;
};

type Result<T> = { key: string; data?: T; error?: ApiError | Error };

/** Ambil data dari API di Client Component. `path = null` berarti belum siap memanggil.
 *  Data lama tetap ditampilkan selama memuat ulang; `loading` diturunkan dari kunci permintaan. */
export function useApi<T>(path: string | null): ApiState<T> {
  const [tick, setTick] = useState(0);
  const [result, setResult] = useState<Result<T>>({ key: "" });
  const key = path === null ? "" : `${path}#${tick}`;

  useEffect(() => {
    if (path === null) return;
    let alive = true;
    api<T>(path)
      .then((data) => alive && setResult({ key, data }))
      .catch((error: ApiError | Error) => alive && setResult((prev) => ({ key, data: prev.data, error })));
    return () => {
      alive = false;
    };
  }, [path, key]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  return { data: result.data, error: result.error, loading: key !== "" && result.key !== key, reload };
}

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) {
    const details = Array.isArray(e.body.details) ? e.body.details.filter((d) => typeof d === "string") : [];
    return details.length ? `${e.body.message} ${details.slice(0, 5).join("; ")}${details.length > 5 ? " …" : ""}` : e.body.message;
  }
  return e instanceof Error ? e.message : "Terjadi kesalahan.";
}
