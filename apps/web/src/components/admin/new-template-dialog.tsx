"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { hasRole, scopeName } from "@/lib/access";
import { api } from "@/lib/api";
import { SCOPE_LABEL } from "@/lib/format";
import type { GuidelineSummary, Template, VersionDetail } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, Dialog, ErrorBox, Field, inputClass, Notice } from "../ui";
import { useAdmin } from "./admin-context";
import { type PdfProposal, PdfProposalPicker } from "./pdf-structure";

const DOC_TYPES: Record<string, string> = {
  undergraduate_thesis: "Laporan Tugas Akhir / Skripsi (S1)",
  undergraduate_thesis_proposal: "Proposal Tugas Akhir (S1)",
  masters_thesis: "Tesis (S2)",
};

/** Template baru yang disusun dari pedoman (peraturan resmi) — bukan dari nol tanpa dasar. */
// Awal nama template untuk usulan nama, mis. "Template Tugas Akhir - Fakultas … - Universitas …"
const DOC_SHORT: Record<string, string> = {
  undergraduate_thesis: "Template Tugas Akhir",
  undergraduate_thesis_proposal: "Template Proposal Tugas Akhir",
  masters_thesis: "Template Tesis",
};

export function NewTemplateDialog({ open, onClose, initialGuidelineId }: { open: boolean; onClose: () => void; initialGuidelineId?: string }) {
  const router = useRouter();
  const { me, org } = useAdmin();
  const guidelines = useApi<GuidelineSummary[]>(open ? "/admin/guidelines" : null);
  const templates = useApi<Template[]>(open ? "/admin/templates" : null);
  const [guidelineId, setGuidelineId] = useState("");
  const [name, setName] = useState("");
  const [docType, setDocType] = useState("undergraduate_thesis");
  const [variant, setVariant] = useState("");
  const [copyFrom, setCopyFrom] = useState("");
  const [fromPdf, setFromPdf] = useState(false);
  const [proposal, setProposal] = useState<PdfProposal>();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [nameTouched, setNameTouched] = useState(false);
  // Dibuka dari panduan langkah: pedoman sudah dipilih.
  useEffect(() => {
    if (open && initialGuidelineId) setGuidelineId(initialGuidelineId); // eslint-disable-line react-hooks/set-state-in-effect -- sinkron dari prop saat dibuka
  }, [open, initialGuidelineId]);

  const editable = (guidelines.data ?? []).filter((g) => hasRole(me, ["template_admin"], { type: g.scope_type, id: g.scope_id }, org));
  const chosen = editable.find((g) => g.id === guidelineId);
  // Nama otomatis dari jenis dokumen + judul pedoman sampai admin mengetik sendiri.
  const shownName = nameTouched ? name : chosen ? `${DOC_SHORT[docType] ?? "Template"} - ${chosen.title}` : name;
  const versions = (templates.data ?? []).flatMap((t) =>
    (t.versions ?? []).filter((v) => v.status !== "archived").map((v) => ({ id: v.id, label: `${t.name} — v${v.version} (${v.status})` })));

  // Alasan tombol "Buat template" belum aktif, ditampilkan di samping tombol.
  const blocker = !guidelineId
    ? "Pilih pedoman yang menjadi dasar di kolom paling atas."
    : !shownName.trim()
      ? "Isi nama template."
      : fromPdf && !proposal
        ? "Pilih contoh PDF dan tunggu sampai susunan bagiannya terbaca."
        : undefined;

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      const r = await api<{ detail: VersionDetail; link: { linked: string[]; skipped: string[] } }>("/admin/templates/from-guideline", {
        method: "POST",
        body: JSON.stringify({ guideline_id: guidelineId, name: shownName.trim(), document_type: docType, variant: variant.trim() || null,
          copy_structure_from_version_id: copyFrom || null }),
      });
      const vid = r.detail.version.id;
      if (fromPdf && proposal) {
        // Struktur dari contoh PDF langsung dipasang; bila ditolak validasi, template tetap dibuat dan admin melihat pesannya.
        try {
          await api(`/admin/template-versions/${vid}/structure`, { method: "PUT", body: JSON.stringify({ structure: proposal.structure }) });
        } catch (err) {
          alert(`Template dibuat, tetapi struktur dari PDF belum dapat dipasang: ${errorMessage(err)}. Gunakan tombol "Usulkan dari contoh PDF" di tab Struktur.`);
        }
      }
      onClose();
      router.push(`/admin/template-versions/${vid}?linked=${r.link.linked.length}`);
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
        <Field label="Nama template" hint="terisi otomatis, boleh diubah"><input required maxLength={200} className={inputClass} placeholder="mis. Template Tugas Akhir - Fakultas Kelautan dan Perikanan - Universitas Syiah Kuala" value={shownName} onChange={(e) => { setNameTouched(true); setName(e.target.value); }} /></Field>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Jenis dokumen">
            <select className={inputClass} value={docType} onChange={(e) => setDocType(e.target.value)}>
              {Object.entries(DOC_TYPES).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
            </select>
          </Field>
          <Field label="Varian" hint="opsional"><input maxLength={60} className={inputClass} placeholder="mis. penelitian empiris" value={variant} onChange={(e) => setVariant(e.target.value)} /></Field>
        </div>
        <Field label="Mulai dari" hint="struktur bab & halaman">
          <select
            className={inputClass}
            value={fromPdf ? "__pdf" : copyFrom}
            onChange={(e) => {
              setFromPdf(e.target.value === "__pdf");
              setCopyFrom(e.target.value === "__pdf" ? "" : e.target.value);
            }}
          >
            <option value="">Kerangka minimum (lengkapi sesuai peraturan)</option>
            <option value="__pdf">Unggah contoh PDF (TA yang diterima / template resmi)</option>
            {versions.map((v) => <option key={v.id} value={v.id}>Salin kerangka: {v.label}</option>)}
          </select>
        </Field>
        <p className="text-xs text-muted">
          {fromPdf
            ? "Paling cepat bila Anda punya contoh tugas akhir yang sudah diterima: susunan bab dibaca dari DAFTAR ISI-nya."
            : copyFrom
              ? "Struktur disalin sebagai titik awal; rujukan halaman dari peraturan asalnya dihapus. Sesuaikan dengan peraturan Anda di tab Struktur."
              : "Hanya halaman judul, pengesahan, daftar isi, Bab 1, dan daftar pustaka. Pilih ini bila susunan fakultas Anda sangat berbeda."}
        </p>
        {fromPdf && <PdfProposalPicker onProposal={setProposal} />}
        <ErrorBox>{error}</ErrorBox>
        <div className="flex flex-wrap items-center justify-end gap-2">
          {blocker && <p className="mr-auto text-sm text-amber-800" role="status">{blocker}</p>}
          <Button onClick={onClose}>Batal</Button>
          <Button type="submit" variant="primary" disabled={busy || !!blocker}>{busy ? "Membuat…" : "Buat template"}</Button>
        </div>
      </form>
    </Dialog>
  );
}
