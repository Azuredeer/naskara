import type { Metadata } from "next";
import { Suspense } from "react";
import { TemplateCatalog } from "@/components/catalog/template-catalog";
import { PublicHeader } from "@/components/public-header";

export const metadata: Metadata = {
  title: "Katalog template",
  description: "Daftar template karya ilmiah yang tersedia per universitas, fakultas, dan program studi.",
};

export default function TemplatesPage() {
  return (
    <div className="flex flex-1 flex-col">
      <Suspense fallback={<div className="h-16 border-b border-border" />}>
        <PublicHeader />
      </Suspense>
      <main className="mx-auto w-full max-w-6xl flex-1 px-6 py-12">
        {/* useSearchParams (?fakultas=) membaca URL di klien */}
        <Suspense fallback={null}>
          <TemplateCatalog />
        </Suspense>
      </main>
    </div>
  );
}
