"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, api } from "../api";
import type { DocContent } from "../doc-types";
import { emptyEquations, missingCaptions } from "./convert";
import { localDraft } from "./local-draft";

export type SaveStatus =
  | { kind: "saved"; at: string | null }
  | { kind: "dirty" }
  | { kind: "saving" }
  | { kind: "retrying"; attempt: number; message: string }
  | { kind: "blocked"; message: string } // belum dikirim: data belum memenuhi syarat minimum (mis. judul gambar kosong)
  | { kind: "invalid"; details: string[] } // ditolak server (422)
  | { kind: "conflict"; serverVersion: number; serverContent: DocContent };

const DEBOUNCE_MS = 2000;

/** Autosave dengan optimistic concurrency: debounce, satu permintaan pada satu waktu, retry backoff,
 *  409 diteruskan ke UI (tidak ada merge otomatis), cadangan lokal tiap perubahan. */
export function useAutosave(documentId: string, initialVersion: number, initialSavedAt: string | null) {
  const [status, setStatus] = useState<SaveStatus>({ kind: "saved", at: initialSavedAt });
  const head = useRef(initialVersion);
  const latest = useRef<DocContent | null>(null);
  const seq = useRef(0); // nomor perubahan lokal terakhir
  const sentSeq = useRef(0); // nomor perubahan yang sudah tersimpan di server
  const inFlight = useRef(false);
  const timer = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const attempt = useRef(0);
  const halted = useRef(false); // berhenti saat konflik sampai pengguna memilih
  const runRef = useRef<() => Promise<void>>(async () => undefined); // untuk pemanggilan ulang dari timer

  const run = useCallback(async (): Promise<void> => {
    clearTimeout(timer.current);
    if (inFlight.current || halted.current || !latest.current || sentSeq.current === seq.current) return;
    const content = latest.current;
    const mySeq = seq.current;
    const missing = missingCaptions({ type: "doc", content: content.sections.flatMap((s) => s.content.content) });
    if (missing.length) {
      setStatus({ kind: "blocked", message: `Isi judul ${missing[0].type === "table" ? "tabel" : "gambar"} terlebih dahulu agar dapat disimpan.` });
      return;
    }
    if (emptyEquations({ type: "doc", content: content.sections.flatMap((s) => s.content.content) }).length) {
      setStatus({ kind: "blocked", message: "Isi persamaan terlebih dahulu agar dapat disimpan." });
      return;
    }
    inFlight.current = true;
    setStatus({ kind: "saving" });
    try {
      const r = await api<{ head_version: number; last_saved_at: string }>(`/documents/${documentId}`, {
        method: "PATCH",
        body: JSON.stringify({ base_version: head.current, content }),
      });
      head.current = r.head_version;
      sentSeq.current = mySeq;
      attempt.current = 0;
      if (seq.current === mySeq) {
        setStatus({ kind: "saved", at: r.last_saved_at });
        void localDraft.remove(documentId);
      }
    } catch (e) {
      if (e instanceof ApiError && e.status === 409 && e.body.code === "version_conflict") {
        halted.current = true;
        const d = e.body.details as { head_version: number; content: DocContent };
        setStatus({ kind: "conflict", serverVersion: d.head_version, serverContent: d.content });
      } else if (e instanceof ApiError && e.status === 422) {
        setStatus({ kind: "invalid", details: Array.isArray(e.body.details) ? (e.body.details as string[]) : [e.body.message] });
      } else if (e instanceof ApiError && (e.status === 401 || e.status === 403 || e.status === 404)) {
        halted.current = true;
        setStatus({ kind: "blocked", message: `${e.body.message} Perubahan disimpan di perangkat ini.` });
      } else {
        attempt.current += 1;
        const delay = Math.min(30_000, 1000 * 2 ** attempt.current);
        setStatus({ kind: "retrying", attempt: attempt.current, message: e instanceof Error ? e.message : "Gagal menyimpan" });
        timer.current = setTimeout(() => void runRef.current(), delay);
      }
    } finally {
      inFlight.current = false;
    }
    // Ada perubahan baru selama permintaan berjalan -> simpan lagi.
    if (!halted.current && seq.current !== sentSeq.current && attempt.current === 0) {
      timer.current = setTimeout(() => void runRef.current(), 300);
    }
  }, [documentId]);

  useEffect(() => {
    runRef.current = run;
  }, [run]);

  const schedule = useCallback(
    (content: DocContent) => {
      latest.current = content;
      seq.current += 1;
      setStatus((s) => (s.kind === "conflict" ? s : { kind: "dirty" }));
      void localDraft.put({ documentId, baseVersion: head.current, content, savedAt: new Date().toISOString() });
      clearTimeout(timer.current);
      if (!halted.current) timer.current = setTimeout(() => void run(), DEBOUNCE_MS);
    },
    [documentId, run],
  );

  /** Simpan sekarang juga (dipakai sebelum membuat/memulihkan revisi). */
  const flush = useCallback(async () => {
    await run();
    // Tunggu permintaan yang sedang berjalan selesai.
    for (let i = 0; i < 50 && inFlight.current; i++) await new Promise((r) => setTimeout(r, 100));
    return sentSeq.current === seq.current;
  }, [run]);

  /** Setelah konflik/pemulihan: pakai versi server sebagai dasar baru. */
  const reset = useCallback((version: number, savedAt: string | null, resendLocal: boolean) => {
    head.current = version;
    halted.current = false;
    attempt.current = 0;
    if (resendLocal && latest.current) {
      seq.current += 1;
      void run();
    } else {
      sentSeq.current = seq.current;
      setStatus({ kind: "saved", at: savedAt });
      void localDraft.remove(documentId);
    }
  }, [documentId, run]);

  // Peringatan saat menutup tab dengan perubahan yang belum tersimpan.
  useEffect(() => {
    const onBeforeUnload = (e: BeforeUnloadEvent) => {
      if (seq.current !== sentSeq.current) e.preventDefault();
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => {
      window.removeEventListener("beforeunload", onBeforeUnload);
      clearTimeout(timer.current);
    };
  }, []);

  return { status, schedule, flush, reset, headVersion: () => head.current };
}
