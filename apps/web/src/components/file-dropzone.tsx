"use client";

// Area unggah yang jelas: tarik & lepas, klik untuk memilih file, atau tempel (Ctrl+V) gambar dari clipboard.
// Tipe dan ukuran diperiksa di sini dulu agar pesan salahnya cepat dan jelas; server tetap memeriksa ulang.
import { ImageUp } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";

export function FileDropzone({
  accept,
  maxBytes,
  disabled,
  label = "Tarik & lepas gambar ke sini",
  hint,
  inputLabel = "Pilih file",
  onFile,
  onReject,
}: {
  /** daftar tipe MIME, mis. ["image/png", "image/jpeg"] */
  accept: string[];
  maxBytes: number;
  disabled?: boolean;
  label?: string;
  hint?: string;
  /** nama aksesibel input file (pembaca layar, tes) */
  inputLabel?: string;
  onFile: (file: File) => void;
  onReject: (message: string) => void;
}) {
  const inputId = useId();
  const input = useRef<HTMLInputElement>(null);
  const zone = useRef<HTMLDivElement>(null);
  const [over, setOver] = useState(false);

  function take(file: File | undefined | null) {
    if (!file || disabled) return;
    if (!accept.includes(file.type)) {
      onReject(`Format "${file.name}" tidak didukung. Gunakan ${accept.map((t) => t.split("/")[1].toUpperCase()).join(" atau ")}.`);
      return;
    }
    if (file.size > maxBytes) {
      onReject(`Ukuran "${file.name}" ${(file.size / 1048576).toFixed(1)} MB, melebihi batas ${Math.round(maxBytes / 1048576)} MB.`);
      return;
    }
    onFile(file);
  }

  // Tempel gambar dari clipboard selama dialog terbuka.
  useEffect(() => {
    function onPaste(e: ClipboardEvent) {
      const item = Array.from(e.clipboardData?.items ?? []).find((i) => i.kind === "file");
      if (item) { e.preventDefault(); take(item.getAsFile()); }
    }
    window.addEventListener("paste", onPaste);
    return () => window.removeEventListener("paste", onPaste);
  });

  return (
    <div
      ref={zone}
      onDragEnter={(e) => { e.preventDefault(); if (!disabled) setOver(true); }}
      onDragOver={(e) => { e.preventDefault(); e.dataTransfer.dropEffect = disabled ? "none" : "copy"; }}
      onDragLeave={(e) => { if (!zone.current?.contains(e.relatedTarget as Node)) setOver(false); }}
      onDrop={(e) => { e.preventDefault(); setOver(false); take(e.dataTransfer.files?.[0]); }}
      className={`flex flex-col items-center justify-center gap-2 rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors ${
        over ? "border-accent bg-accent-soft" : "border-border-strong bg-subtle/60"
      } ${disabled ? "opacity-60" : ""}`}
      data-testid="dropzone"
    >
      <span className={`grid size-12 place-items-center rounded-lg ${over ? "bg-accent text-white" : "bg-surface text-muted shadow-card"}`}>
        <ImageUp aria-hidden className="size-6 text-ink" />
      </span>
      <p className="font-semibold">{over ? "Lepaskan untuk mengunggah" : label}</p>
      <p className="text-sm text-muted">atau</p>
      <label
        htmlFor={inputId}
        className={`inline-flex h-10 cursor-pointer items-center rounded-lg border border-border-strong bg-surface px-4 text-sm font-medium text-foreground shadow-card transition-colors hover:bg-[#faf9f6] ${disabled ? "pointer-events-none" : ""}`}
      >
        Pilih file dari komputer
      </label>
      <input
        ref={input}
        id={inputId}
        type="file"
        aria-label={inputLabel}
        accept={accept.join(",")}
        disabled={disabled}
        className="sr-only"
        onChange={(e) => { take(e.target.files?.[0]); e.target.value = ""; }}
      />
      {hint && <p className="text-xs text-muted">{hint}</p>}
    </div>
  );
}
