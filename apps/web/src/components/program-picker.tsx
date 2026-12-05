"use client";

import { useId, useMemo, useState } from "react";
import { matchPrograms, programOptions } from "@/lib/org";
import type { OrgTree } from "@/lib/types";
import { useApi } from "@/lib/use-api";

/**
 * Pilih prodi dengan mengetik nama prodi/fakultas/kampus. Nilai dikirim lewat input tersembunyi `name`
 * (untuk form biasa) dan `onChange`. Data organisasi dari /org/public (tanpa login).
 */
export function ProgramPicker({
  name = "study_program_id",
  value,
  onChange,
}: {
  name?: string;
  value?: string | null;
  onChange?: (id: string | null) => void;
}) {
  const org = useApi<OrgTree>("/org/public");
  const options = useMemo(() => programOptions(org.data), [org.data]);
  const [selected, setSelected] = useState<string | null>(value ?? null);
  const [query, setQuery] = useState("");
  const listId = useId();
  const current = options.find((o) => o.id === selected);
  const results = matchPrograms(options, query);

  function choose(id: string | null) {
    setSelected(id);
    setQuery("");
    onChange?.(id);
  }

  return (
    <div className="space-y-1.5">
      <input type="hidden" name={name} value={selected ?? ""} />
      {current ? (
        <div className="flex items-start justify-between gap-2 rounded-md border border-border bg-background px-3 py-2 text-sm">
          <span>
            <span className="font-medium">{current.name}</span>
            <span className="block text-xs text-muted">{current.faculty} · {current.university}</span>
          </span>
          <button type="button" className="text-xs text-accent underline" onClick={() => choose(null)}>Ganti</button>
        </div>
      ) : (
        <>
          <input
            type="search"
            aria-label="Cari program studi"
            aria-controls={listId}
            placeholder={org.data ? "Ketik nama prodi, fakultas, atau kampus" : "Memuat daftar kampus…"}
            disabled={!org.data}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full rounded-md border border-border bg-surface px-3 py-2 text-sm outline-none focus:border-accent focus:ring-2 focus:ring-accent/20"
          />
          {query.trim() && (
            <ul id={listId} aria-label="Hasil pencarian program studi" className="max-h-60 overflow-y-auto rounded-md border border-border bg-surface text-sm">
              {results.length ? results.map((o) => (
                <li key={o.id}>
                  <button type="button" className="w-full px-3 py-1.5 text-left hover:bg-background" onClick={() => choose(o.id)}>
                    <span className="font-medium">{o.name}</span>
                    <span className="block text-xs text-muted">{o.faculty} · {o.university}</span>
                  </button>
                </li>
              )) : (
                <li className="px-3 py-2 text-muted">Tidak ditemukan. Kampus Anda belum terdaftar? Lewati dulu; admin dapat menambahkannya.</li>
              )}
            </ul>
          )}
        </>
      )}
    </div>
  );
}
