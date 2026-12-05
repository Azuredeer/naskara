"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { hasRole, scopeName } from "@/lib/access";
import { api } from "@/lib/api";
import { SCOPE_LABEL } from "@/lib/format";
import type { GuidelineSummary, Template, VersionDetail } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, Dialog, ErrorBox, Field, inputClass, Notice } from "../ui";
import { useAdmin } from "./admin-context";

const DOC_TYPES: Record<string, string> = {
  undergraduate_thesis: "Laporan Tugas Akhir / Skripsi (S1)",
  undergraduate_thesis_proposal: "Proposal Tugas Akhir (S1)",
  masters_thesis: "Tesis (S2)",
};

/** Template baru yang disusun dari pedoman (peraturan resmi) — bukan dari nol tanpa dasar. */
export function NewTemplateDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const router = useRouter();
  const { me, org } = useAdmin();
  const guidelines = useApi<GuidelineSummary[]>(open ? "/admin/guidelines" : null);
  const templates = useApi<Template[]>(open ? "/admin/templates" : null);
  const [guidelineId, setGuidelineId] = useState("");
  const [name, setName] = useState("");
  const [docType, setDocType] = useState("undergraduate_thesis");
  const [variant, setVariant] = useState("");
  const [copyFrom, setCopyFrom] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();

  const editable = (guidelines.data ?? []).filter((g) => hasRole(me, ["template_admin"], { type: g.scope_type, id: g.scope_id }, org));
  const versions = (templates.data ?? []).flatMap((t) =>
    (t.versions ?? []).filter((v) => v.status !== "archived").map((v) => ({ id: v.id, label: `${t.name} — v${v.version} (${v.status})` })));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      const r = await api<{ detail: VersionDetail; link: { linked: string[]; skipped: string[] } }>("/admin/templates/from-guideline", {
        method: "POST",
        body: JSON.stringify({ guideline_id: guidelineId, name: name.trim(), document_type: docType, variant: variant.trim() || null,
          copy_structure_from_version_id: copyFrom || null }),
      });
      onClose();
      router.push(`/admin/template-versions/${r.detail.version.id}?linked=${r.link.linked.length}`);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title="Template baru dari peraturan" wide>
      <form onSubmit={submit} className="space-y-3">
        <Notice>Setiap template harus didasari peraturan resmi. Catat dulu aturan dari peraturan prodi/fakultas/universitas di menu <b>Pedoman</b>; aturan itu otomatis ditautkan ke template ini.</Notice>
        <Field label="Pedoman (peraturan resmi) yang menjadi dasar">
          <select required className={inputClass} value={guidelineId} onChange={(e) => setGuidelineId(e.target.value)}>
            <option value="">— pilih pedoman —</option>
            {editable.map((g) => (
              <option key={g.id} value={g.id}>{g.title} · {SCOPE_LABEL[g.scope_type]} {scopeName(g.scope_type, g.scope_id, org)}</option>
            ))}
          </select>
        </Field>
        {guidelines.data && !editable.length && <p className="text-sm text-amber-800">Belum ada pedoman di cakupan Anda. Buat pedoman dan unggah peraturannya terlebih dahulu.</p>}
        <Field label="Nama template"><input required maxLength={200} className={inputClass} placeholder="mis. Skripsi Prodi Informatika" value={name} onChange={(e) => setName(e.target.value)} /></Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Jenis dokumen">
            <select className={inputClass} value={docType} onChange={(e) => setDocType(e.target.value)}>
              {Object.entries(DOC_TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          <Field label="Varian" hint="opsional"><input maxLength={60} className={inputClass} placeholder="mis. penelitian empiris" value={variant} onChange={(e) => setVariant(e.target.value)} /></Field>
        </div>
        <Field label="Mulai dari" hint="struktur bab & halaman">
          <select className={inputClass} value={copyFrom} onChange={(e) => setCopyFrom(e.target.value)}>
            <option value="">Kerangka minimum (lengkapi sesuai peraturan)</option>
            {versions.map((v) => <option key={v.id} value={v.id}>Salin kerangka: {v.label}</option>)}
          </select>
        </Field>
        {copyFrom && <p className="text-xs text-muted">Struktur disalin sebagai titik awal; rujukan halaman dari peraturan asalnya dihapus. Sesuaikan dengan peraturan Anda di tab Struktur.</p>}
        <ErrorBox>{error}</ErrorBox>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={busy || !guidelineId || !name.trim()}>{busy ? "Membuat…" : "Buat template"}</Button>
        </div>
      </form>
    </Dialog>
  );
}
