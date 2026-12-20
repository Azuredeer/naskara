"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import type { Asset } from "@/lib/doc-types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, Dialog, Empty, ErrorBox, Field, inputClass, Loading } from "../ui";
import { FileDropzone } from "../file-dropzone";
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
        <FileDropzone
          accept={["image/png", "image/jpeg"]}
          maxBytes={10 * 1024 * 1024}
          disabled={uploading}
          inputLabel="Unggah gambar baru (PNG/JPEG)"
          hint="PNG atau JPEG, maksimal 10 MB. Bisa juga tempel gambar dengan Ctrl+V."
          onFile={(f) => void upload(f)}
          onReject={setError}
        />
        {uploading && <Loading label="Mengunggah…" />}
        <ErrorBox>{error}</ErrorBox>
        {assets.loading && !assets.data ? (
          <Loading />
        ) : !assets.data?.length ? (
          <Empty>Belum ada gambar di dokumen ini.</Empty>
        ) : (
          <>
          <p className="text-sm font-semibold">Gambar di dokumen ini <span className="font-normal text-muted">(klik untuk memilih)</span></p>
          <ul className="grid grid-cols-3 gap-3 sm:grid-cols-4">
            {assets.data.map((a) => (
              <li key={a.id}>
                <button
                  type="button"
                  onClick={() => setSelected(a.id)}
                  className={`relative block w-full overflow-hidden rounded-md border-2 bg-background ${selected === a.id ? "border-accent ring-2 ring-accent/30" : "border-border hover:border-border-strong"}`}
                  aria-pressed={selected === a.id}
                  aria-label={`Pilih ${a.original_filename ?? "gambar"}`}
                >
                  {/* eslint-disable-next-line @next/next/no-img-element -- gambar privat dari API */}
                  <img src={assetUrl(documentId, a.id)} alt={a.original_filename ?? ""} className="h-24 w-full object-contain" />
                  <span className="block truncate px-1 py-0.5 text-xs text-muted">{a.original_filename ?? `${a.width_px}×${a.height_px}`}</span>
                </button>
              </li>
            ))}
          </ul>
          </>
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
