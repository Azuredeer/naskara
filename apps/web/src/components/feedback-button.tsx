"use client";

import { MessageSquareText } from "lucide-react";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { api } from "@/lib/api";
import { documentIdFromPath, lastRenderJob } from "@/lib/feedback";
import { errorMessage } from "@/lib/use-api";
import { Button, Dialog, ErrorBox, Field, inputClass } from "./ui";

const CATEGORIES = [
  { id: "bug", label: "Ada yang tidak berfungsi" },
  { id: "suggestion", label: "Saran" },
  { id: "question", label: "Pertanyaan" },
] as const;

export function FeedbackButton() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button type="button" className="inline-flex h-9 items-center gap-1.5 rounded-md px-3 text-sm text-muted hover:bg-subtle hover:text-foreground" onClick={() => setOpen(true)}>
        <MessageSquareText aria-hidden className="size-4" />
        <span className="hidden md:inline">Umpan balik</span>
        <span className="sr-only md:hidden">Umpan balik</span>
      </button>
      {open && <FeedbackDialog onClose={() => setOpen(false)} />}
    </>
  );
}

function FeedbackDialog({ onClose }: { onClose: () => void }) {
  const path = usePathname();
  const documentId = documentIdFromPath(path);
  const [category, setCategory] = useState<(typeof CATEGORIES)[number]["id"]>("bug");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>();
  const [sent, setSent] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(undefined);
    try {
      await api("/feedback", {
        method: "POST",
        body: JSON.stringify({
          category, message: message.trim(), page_path: path,
          document_id: documentId ?? null, render_job_id: documentId ? (lastRenderJob(documentId) ?? null) : null,
        }),
      });
      setSent(true);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog open onClose={onClose} title="Kirim umpan balik">
      {sent ? (
        <div className="space-y-3 text-sm">
          <p role="status">Terima kasih, umpan balik Anda sudah terkirim ke tim pengelola.</p>
          <div className="flex justify-end"><Button variant="primary" onClick={onClose}>Selesai</Button></div>
        </div>
      ) : (
        <form className="space-y-3" onSubmit={submit}>
          <fieldset className="flex flex-wrap gap-3 text-sm">
            <legend className="sr-only">Jenis umpan balik</legend>
            {CATEGORIES.map((c) => (
              <label key={c.id} className="flex items-center gap-1.5">
                <input type="radio" name="category" value={c.id} checked={category === c.id} onChange={() => setCategory(c.id)} />
                {c.label}
              </label>
            ))}
          </fieldset>
          <Field label="Ceritakan" hint={category === "bug" ? "apa yang Anda lakukan dan apa yang terjadi" : undefined}>
            <textarea autoFocus required rows={5} maxLength={4000} className={inputClass} value={message} onChange={(e) => setMessage(e.target.value)} />
          </Field>
          {documentId && <p className="text-xs text-muted">Dokumen yang sedang dibuka dan status PDF terakhir ikut terlampir agar tim dapat memeriksanya. Isi dokumen tidak dikirim.</p>}
          <ErrorBox>{error}</ErrorBox>
          <div className="flex justify-end gap-2">
            <Button onClick={onClose}>Batal</Button>
            <Button type="submit" variant="primary" disabled={busy || !message.trim()}>Kirim</Button>
          </div>
        </form>
      )}
    </Dialog>
  );
}
