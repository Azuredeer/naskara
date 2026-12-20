import type { Metadata } from "next";
import { Suspense } from "react";
import { PublicHeader } from "@/components/public-header";
import { VerifyPdf } from "@/components/verify/verify-pdf";

export const metadata: Metadata = {
  title: "Verifikasi PDF",
  description: "Periksa apakah PDF tugas akhir persis seperti yang dibuat di Naskara, tanpa perlu masuk.",
};

// Terbuka untuk siapa saja (pembimbing, penguji, staf prodi). Berkas tidak disimpan: server hanya menghitung SHA-256.
export default function VerifyPage() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b border-border" />}>
        <PublicHeader />
      </Suspense>
      <main className="mx-auto w-full max-w-2xl flex-1 px-6 pb-24 pt-12 lg:pt-16">
        <p className="text-sm text-muted">Verifikasi</p>
        <h1 className="mt-3 font-display text-4xl leading-[1.1] tracking-[-0.02em]">Apakah PDF ini asli dari Naskara</h1>
        <p className="mt-5 leading-relaxed text-muted">
          Setiap PDF draf dan final yang dibuat Naskara dicatat sidik jarinya (SHA-256) di buku besar bertanda tangan, lalu dicap waktu ke
          blockchain Bitcoin. Unggah PDF yang Anda terima untuk melihat kapan dibuat dan apakah ada yang diubah sesudahnya.
        </p>
        <div className="mt-10">
          <VerifyPdf />
        </div>
        <p className="mt-10 text-xs leading-relaxed text-faint">
          Berkas tidak disimpan. Isi dokumen tidak pernah dikirim ke blockchain, hanya sidik jarinya. PDF yang dibuka lalu disimpan ulang
          di aplikasi lain (mis. setelah diberi anotasi) memiliki sidik jari berbeda dan akan terbaca tidak dikenal.
        </p>
      </main>
    </div>
  );
}
