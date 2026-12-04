"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { Asset } from "@/lib/doc-types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, Dialog, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";
import { assetUrl, useDocumentId } from "./document-context";

export function AssetPicker({ open, onClose, onInsert }: { open: boolean; onClose: () => void; onInsert: (assetId: string, caption: string) => void }) {
  const documentId = useDocumentId();
  const assets = useApi<Asset[]>(open ? `/documents/${documentId}/assets` : null);
  const [selected, setSelected] = useState<string>();
  const [caption, setCaption] = useState("");
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string>();

  async function upload(file: File) {
    setUploading(true);
    setError(undefined);
    try {
      const form = new FormData();
      form.append("file", file);
      const a = await api<Asset>(`/documents/${documentId}/assets`, { method: "POST", body: form });
      setSelected(a.id);
      assets.reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setUploading(false);
    }
  }

  return (
    <Dialog open={open} onClose={onClose} title="Sisipkan gambar" wide>
      <div className="space-y-4">
        <Field label="Unggah gambar baru" hint="PNG/JPEG, maks. 10 MB">
          <input
            type="file"
            accept="image/png,image/jpeg"
            disabled={uploading}
            className="text-sm"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f) void upload(f);
              e.target.value = "";
            }}
          />
        </Field>
        {uploading && <Loading label="Mengunggah…" />}
        <ErrorBox>{error}</ErrorBox>
        {assets.loading && !assets.data ? (
          <Loading />
        ) : !assets.data?.length ? (
          <Empty>Belum ada gambar di dokumen ini.</Empty>
        ) : (
          <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4">
            {assets.data.map((a) => (
              <li key={a.id}>
                <button
                  type="button"
                  onClick={() => setSelected(a.id)}
                  className={`block w-full overflow-hidden rounded-md border-2 bg-background ${selected === a.id ? "border-accent" : "border-transparent"}`}
                  aria-label={`Pilih ${a.original_filename ?? "gambar"}`}
                >
                  {/* eslint-disable-next-line @next/next/no-img-element -- gambar privat dari API */}
                  <img src={assetUrl(documentId, a.id)} alt={a.original_filename ?? ""} className="h-24 w-full object-contain" />
                  <span className="block truncate px-1 py-0.5 text-xs text-muted">{a.original_filename ?? `${a.width_px}×${a.height_px}`}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        <Field label="Judul gambar" hint="wajib, tanpa titik di akhir">
          <input className={inputClass} value={caption} onChange={(e) => setCaption(e.target.value)} placeholder="mis. Diagram alir penelitian" />
        </Field>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button
            variant="primary"
            disabled={!selected || !caption.trim()}
            onClick={() => {
              onInsert(selected!, caption.trim());
              setCaption("");
              setSelected(undefined);
            }}
          >
            Sisipkan
          </Button>
        </div>
      </div>
    </Dialog>
  );
}
