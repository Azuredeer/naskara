"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { DocContent, DocumentOut, Revision } from "@/lib/doc-types";
import { formatDate } from "@/lib/format";
import { errorMessage, useApi } from "@/lib/use-api";
import { Badge, Button, Dialog, Empty, ErrorBox, Loading } from "../ui";

const REASON: Record<Revision["reason"], string> = {
  manual: "Disimpan manual",
  periodic: "Otomatis",
  render: "Saat render",
  migration: "Migrasi template",
  restore: "Sebelum pemulihan",
};

export function RevisionsPanel({
  documentId,
  flush,
  headVersion,
  onRestored,
}: {
  documentId: string;
  flush: () => Promise<boolean>;
  headVersion: () => number;
  onRestored: (doc: DocumentOut) => void;
}) {
  const revs = useApi<Revision[]>(`/documents/${documentId}/revisions`);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  async function snapshot() {
    setBusy(true);
    setError(undefined);
    try {
      if (!(await flush())) throw new Error("Perubahan terakhir belum tersimpan; coba lagi sebentar.");
      await api(`/documents/${documentId}/revisions`, { method: "POST" });
      revs.reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function restore(r: Revision) {
    if (!confirm(`Pulihkan revisi #${r.revision_no}? Isi sekarang disimpan dulu sebagai revisi agar bisa dikembalikan.`)) return;
    setBusy(true);
    setError(undefined);
    try {
      if (!(await flush())) throw new Error("Perubahan terakhir belum tersimpan; coba lagi sebentar.");
      const doc = await api<DocumentOut>(`/documents/${documentId}/revisions/${r.id}/restore`, {
        method: "POST",
        body: JSON.stringify({ base_version: headVersion() }),
      });
      onRestored(doc);
      revs.reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-3">
      <Button variant="primary" size="sm" disabled={busy} onClick={snapshot}>Simpan revisi sekarang</Button>
      <ErrorBox>{error}</ErrorBox>
      {revs.loading && !revs.data ? (
        <Loading />
      ) : !revs.data?.length ? (
        <Empty>Belum ada revisi.</Empty>
      ) : (
        <ul className="divide-y divide-border text-sm">
          {revs.data.map((r) => (
            <li key={r.id} className="flex items-center justify-between gap-2 py-2">
              <span>
                <span className="font-medium">#{r.revision_no}</span> <Badge>{REASON[r.reason]}</Badge>
                <span className="block text-xs text-muted">{formatDate(r.created_at, true)}</span>
              </span>
              <Button size="sm" variant="ghost" disabled={busy} onClick={() => restore(r)}>Pulihkan</Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const META_LABEL: Record<string, string> = {
  title: "Judul", title_en: "Judul (Inggris)", author: "Nama", student_id: "NPM", birth_place_date: "Tempat, tanggal lahir",
  degree: "Gelar", study_program: "Program studi", department: "Departemen", faculty: "Fakultas", university: "Universitas",
  city: "Kota", month: "Bulan", year: "Tahun", "supervisors.0.name": "Nama pembimbing 1", "supervisors.1.name": "Nama pembimbing 2",
  "dean.name": "Nama dekan", "program_coordinator.name": "Nama koordinator prodi", passed_date: "Tanggal lulus",
  approved_date: "Tanggal disahkan", signed_date: "Tanggal pernyataan", keywords_id: "Kata kunci", keywords_en: "Keywords (Inggris)",
};

/** Ubah pesan teknis dari API menjadi kalimat untuk mahasiswa. */
export function friendly(msg: string): string {
  const m = msg.match(/^metadata '([^']+)' wajib diisi untuk halaman '([^']+)'$/);
  if (m) return `${META_LABEL[m[1]] ?? m[1]} belum diisi (dipakai di ${m[2]}) — lengkapi di Data dokumen`;
  return msg;
}

export function ValidationPanel({ documentId, flush }: { documentId: string; flush: () => Promise<boolean> }) {
  const [tick, setTick] = useState(0);
  const v = useApi<{ ok: boolean; errors: string[]; warnings: string[] }>(`/documents/${documentId}/validation?t=${tick}`);
  return (
    <div className="space-y-3 text-sm">
      <div className="flex items-center justify-between">
        {v.data && <Badge tone={v.data.ok ? "green" : "amber"}>{v.data.ok ? "Lengkap" : `${v.data.errors.length} hal perlu dilengkapi`}</Badge>}
        <Button size="sm" onClick={async () => { await flush(); setTick((t) => t + 1); }}>Periksa ulang</Button>
      </div>
      <p className="text-xs text-muted">Kelengkapan wajib dipenuhi sebelum PDF dapat dibuat. Dokumen tetap tersimpan walau belum lengkap.</p>
      {v.loading && !v.data && <Loading />}
      {v.data && (
        <>
          {v.data.errors.length > 0 && (
            <ul className="list-disc space-y-1 pl-5 text-danger">{v.data.errors.map((e) => <li key={e}>{friendly(e)}</li>)}</ul>
          )}
          {v.data.warnings.length > 0 && (
            <>
              <p className="font-medium text-amber-800">Saran</p>
              <ul className="list-disc space-y-1 pl-5 text-amber-900">{v.data.warnings.map((e) => <li key={e}>{e}</li>)}</ul>
            </>
          )}
          {v.data.ok && !v.data.warnings.length && <p className="text-emerald-700">Semua bagian wajib sudah terisi.</p>}
        </>
      )}
    </div>
  );
}

export function ConflictDialog({
  open,
  onUseServer,
  onKeepMine,
}: {
  open: boolean;
  serverContent?: DocContent;
  onUseServer: () => void;
  onKeepMine: () => void;
}) {
  return (
    <Dialog open={open} onClose={() => undefined} title="Dokumen diubah di tempat lain">
      <div className="space-y-3 text-sm">
        <p>
          Dokumen ini baru saja disimpan dari tab atau perangkat lain. Perubahan Anda di sini <b>belum</b> disimpan.
          Pilih versi yang ingin dipakai:
        </p>
        <ul className="list-disc space-y-1 pl-5 text-muted">
          <li><b>Muat versi tersimpan</b>: perubahan di tab ini dibuang.</li>
          <li><b>Pakai versi saya</b>: versi tersimpan dicatat dulu di riwayat revisi, lalu ditimpa dengan isi tab ini.</li>
        </ul>
        <div className="flex justify-end gap-2">
          <Button onClick={onUseServer}>Muat versi tersimpan</Button>
          <Button variant="primary" onClick={onKeepMine}>Pakai versi saya</Button>
        </div>
      </div>
    </Dialog>
  );
}
