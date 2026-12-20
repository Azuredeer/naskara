"use client";

import { Check, FileSearch, TriangleAlert } from "lucide-react";
import { useRef, useState } from "react";
import type { Anchor } from "@/components/editor/integrity-card";
import { formatDate } from "@/lib/format";
import { Button, ErrorBox } from "../ui";

type Result =
  | { found: false; sha256: string }
  | {
      found: true;
      sha256: string;
      block_seq: number;
      created_at: string;
      kind: "draft" | "export";
      pages: number | null;
      document_title: string | null;
      signature_valid: boolean;
      chain_ok: boolean;
      anchor: Anchor | null;
    };

export function VerifyPdf() {
  const input = useRef<HTMLInputElement>(null);
  const [name, setName] = useState<string>();
  const [result, setResult] = useState<Result>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function check(file: File) {
    setName(file.name);
    setResult(undefined);
    setError(undefined);
    setBusy(true);
    try {
      const body = new FormData();
      body.append("file", file);
      const r = await fetch("/api/v1/verify/pdf", { method: "POST", body, credentials: "same-origin" });
      const json = await r.json();
      if (!r.ok) throw new Error(json?.error?.message ?? "Pemeriksaan gagal. Coba lagi.");
      setResult(json as Result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Pemeriksaan gagal. Coba lagi.");
    } finally {
      setBusy(false);
    }
  }

  const ok = result?.found && result.signature_valid && result.chain_ok;
  return (
    <div className="space-y-4">
      <label
        className="flex cursor-pointer flex-col items-center gap-3 rounded-lg border border-dashed border-border-strong bg-surface px-6 py-10 text-center transition-colors hover:bg-subtle"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          const f = e.dataTransfer.files[0];
          if (f) void check(f);
        }}
      >
        <FileSearch aria-hidden className="size-6 text-muted" strokeWidth={1.5} />
        <span className="font-medium">{busy ? "Memeriksa…" : name ?? "Pilih atau tarik PDF ke sini"}</span>
        <span className="text-sm text-muted">Maksimal 60 MB</span>
        <input
          ref={input}
          type="file"
          accept="application/pdf,.pdf"
          className="sr-only"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) void check(f);
            e.target.value = "";
          }}
        />
      </label>
      <ErrorBox>{error}</ErrorBox>
      {result && (
        <section role="status" className="space-y-3 rounded-lg border border-border bg-surface p-5">
          <p className={`flex items-center gap-2 font-medium ${ok ? "text-teal" : "text-danger"}`}>
            {ok ? <Check aria-hidden className="size-5" strokeWidth={1.5} /> : <TriangleAlert aria-hidden className="size-5" strokeWidth={1.5} />}
            {!result.found
              ? "Tidak dikenal: PDF ini tidak tercatat, atau sudah diubah sesudah dibuat"
              : ok
                ? "Asli: persis sama dengan PDF yang dibuat Naskara"
                : "Tercatat, tetapi catatannya tidak lolos pemeriksaan tanda tangan"}
          </p>
          {result.found && (
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-sm">
              {result.document_title && (
                <>
                  <dt className="text-muted">Judul</dt>
                  <dd>{result.document_title}</dd>
                </>
              )}
              <dt className="text-muted">Jenis</dt>
              <dd>{result.kind === "export" ? "PDF final" : "PDF draf (bertanda DRAF)"}{result.pages ? `, ${result.pages} halaman` : ""}</dd>
              <dt className="text-muted">Dibuat</dt>
              <dd>{formatDate(result.created_at, true)}</dd>
              <dt className="text-muted">Catatan</dt>
              <dd>Blok #{result.block_seq}, tanda tangan {result.signature_valid ? "sah" : "tidak sah"}</dd>
              <dt className="text-muted">Bitcoin</dt>
              <dd>
                {result.anchor ? (
                  <>
                    Dicap {formatDate(result.anchor.created_at, true)}.{" "}
                    <a className="text-accent underline" href={result.anchor.block_url}>Blok</a>{" · "}
                    <a className="text-accent underline" href={result.anchor.ots_url}>Bukti .ots</a>
                  </>
                ) : (
                  "Menunggu pencapan berikutnya"
                )}
              </dd>
            </dl>
          )}
          <p className="break-all font-mono text-xs text-faint">SHA-256 {result.sha256}</p>
          <Button size="sm" variant="ghost" onClick={() => input.current?.click()}>Periksa PDF lain</Button>
        </section>
      )}
    </div>
  );
}
