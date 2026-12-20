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

// Cache di memori tab (hilang saat muat ulang penuh, termasuk login/logout yang memakai navigasi penuh).
// Halaman yang pernah dibuka tampil seketika dari cache sambil data terbaru diambil di belakang
// (stale-while-revalidate). Permintaan GET yang sama dan sedang berjalan dipakai bersama.
const cache = new Map<string, unknown>();
const inflight = new Map<string, Promise<unknown>>();
const CACHE_MAX = 200;

function fetchShared<T>(path: string): Promise<T> {
  let p = inflight.get(path) as Promise<T> | undefined;
  if (!p) {
    p = api<T>(path).then((data) => {
      if (cache.size >= CACHE_MAX) cache.delete(cache.keys().next().value as string);
      cache.set(path, data);
      return data;
    });
    const shared = p.finally(() => inflight.delete(path));
    shared.catch(() => {});
    inflight.set(path, shared);
  }
  return p;
}

/** Buang cache (mis. setelah perubahan yang memengaruhi banyak halaman). Tanpa argumen: semua. */
export function invalidateApi(prefix?: string) {
  for (const k of [...cache.keys()]) if (!prefix || k.startsWith(prefix)) cache.delete(k);
}

/** Ambil data dari API di Client Component. `path = null` berarti belum siap memanggil.
 *  Data lama tetap ditampilkan selama memuat ulang; `loading` diturunkan dari kunci permintaan. */
export function useApi<T>(path: string | null): ApiState<T> {
  const [tick, setTick] = useState(0);
  const [result, setResult] = useState<Result<T>>({ key: "" });
  const key = path === null ? "" : `${path}#${tick}`;

  useEffect(() => {
    if (path === null) return;
    let alive = true;
    // reload() selalu mengambil ulang; pemanggilan pertama boleh memakai permintaan yang sedang berjalan.
    const run = tick > 0 ? api<T>(path).then((d) => (cache.set(path, d), d)) : fetchShared<T>(path);
    run
      .then((data) => alive && setResult({ key, data }))
      .catch((error: ApiError | Error) => alive && setResult((prev) => ({ key, data: prev.data, error })));
    return () => {
      alive = false;
    };
  }, [path, key, tick]);

  const reload = useCallback(() => setTick((t) => t + 1), []);
  const fresh = path !== null && result.key.startsWith(`${path}#`);
  const data = fresh ? result.data : ((path !== null ? (cache.get(path) as T | undefined) : undefined) ?? result.data);
  return { data, error: fresh ? result.error : undefined, loading: key !== "" && result.key !== key, reload };
}

export function errorMessage(e: unknown): string {
  if (e instanceof ApiError) {
    const details = Array.isArray(e.body.details) ? e.body.details.filter((d) => typeof d === "string") : [];
    return details.length ? `${e.body.message} ${details.slice(0, 5).join("; ")}${details.length > 5 ? " …" : ""}` : e.body.message;
  }
  return e instanceof Error ? e.message : "Terjadi kesalahan.";
}
