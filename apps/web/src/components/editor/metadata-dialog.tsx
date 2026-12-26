"use client";

import { useState } from "react";
import type { Metadata, Person } from "@/lib/doc-types";
import { chosenFormat, type FormatOption } from "@/lib/format-options";
import { Button, Dialog, Field, inputClass } from "../ui";

type TextKey = Exclude<keyof Metadata, "supervisors" | "dean" | "program_coordinator" | "keywords_id" | "keywords_en" | "year">;

const GROUPS: { title: string; fields: [TextKey, string][] }[] = [
  { title: "Judul", fields: [["title", "Judul (Indonesia)"], ["title_en", "Judul (Inggris)"]] },
  {
    title: "Penulis",
    fields: [["author", "Nama lengkap"], ["student_id", "NPM"], ["birth_place_date", "Tempat, tanggal lahir"]],
  },
  {
    title: "Institusi",
    fields: [["degree", "Gelar yang diperoleh"], ["study_program", "Program studi"], ["department", "Departemen"], ["faculty", "Fakultas"], ["university", "Universitas"], ["city", "Kota"], ["month", "Bulan (halaman judul)"]],
  },
  { title: "Tanggal", fields: [["passed_date", "Tanggal lulus"], ["approved_date", "Tanggal disahkan"], ["signed_date", "Tanggal pernyataan"]] },
];

export function MetadataDialog({
  open,
  metadata,
  required,
  options,
  onClose,
  onSave,
}: {
  open: boolean;
  metadata: Metadata;
  required: Set<string>;
  options?: FormatOption[];
  onClose: () => void;
  onSave: (m: Metadata) => void;
}) {
  const [m, setM] = useState<Metadata>(metadata);
  const [kwId, setKwId] = useState((metadata.keywords_id ?? []).join(", "));
  const [kwEn, setKwEn] = useState((metadata.keywords_en ?? []).join(", "));
  const set = (k: keyof Metadata, v: unknown) => setM((cur) => ({ ...cur, [k]: v === "" ? null : v }));
  const mark = (k: string) => (required.has(k) ? " *" : "");
  const sup = m.supervisors?.length ? m.supervisors : [{ name: "", nip: "" }];

  function person(label: string, key: "dean" | "program_coordinator") {
    const p = m[key] ?? { name: "", nip: "" };
    return (
      <div className="grid grid-cols-2 gap-3">
        <Field label={`${label} — nama${mark(`${key}.name`)}`}>
          <input className={inputClass} value={p.name} onChange={(e) => set(key, e.target.value || p.nip ? { ...p, name: e.target.value } : null)} />
        </Field>
        <Field label="NIP"><input className={inputClass} value={p.nip ?? ""} onChange={(e) => set(key, { ...p, nip: e.target.value || null })} /></Field>
      </div>
    );
  }

  function save() {
    const split = (s: string) => s.split(",").map((x) => x.trim()).filter(Boolean);
    const supervisors = sup.filter((p) => p.name.trim()).map((p) => ({ name: p.name.trim(), nip: p.nip?.trim() || null }));
    const clean = (p: Person | null | undefined) => (p && p.name.trim() ? { name: p.name.trim(), nip: p.nip?.trim() || null } : null);
    onSave({
      ...m,
      title: (m.title ?? "").trim() || metadata.title,
      author: (m.author ?? "").trim() || metadata.author,
      supervisors,
      dean: clean(m.dean),
      program_coordinator: clean(m.program_coordinator),
      keywords_id: split(kwId),
      keywords_en: split(kwEn),
    });
  }

  return (
    <Dialog open={open} onClose={onClose} title="Data dokumen" wide>
      <div className="space-y-5">
        <p className="text-sm text-muted">Dipakai untuk halaman judul, pengesahan, pernyataan, dan abstrak. Tanda * = wajib menurut template.</p>
        {!!options?.length && (
          <fieldset className="space-y-3">
            <legend className="mb-1 text-sm font-semibold">Format</legend>
            <p className="text-sm text-muted">Pilihan yang disediakan template. Aturan setiap pilihan berasal dari pedoman yang dirujuknya.</p>
            <div className="grid grid-cols-2 gap-3">
              {options.map((o) => {
                const value = chosenFormat(options, m.format_options)[o.key];
                const help = o.choices.find((c) => c.value === value)?.help ?? o.help;
                return (
                  <Field key={o.key} label={o.label} hint={help ?? undefined}>
                    <select
                      className={inputClass}
                      value={value}
                      onChange={(e) => setM((cur) => ({ ...cur, format_options: { ...(cur.format_options ?? {}), [o.key]: e.target.value } }))}
                    >
                      {o.choices.map((c) => (
                        <option key={c.value} value={c.value}>{c.label}</option>
                      ))}
                    </select>
                  </Field>
                );
              })}
            </div>
          </fieldset>
        )}
        {GROUPS.map((g) => (
          <fieldset key={g.title} className="space-y-3">
            <legend className="mb-1 text-sm font-semibold">{g.title}</legend>
            <div className="grid grid-cols-2 gap-3">
              {g.fields.map(([k, label]) => (
                <Field key={k} label={label + mark(k)}>
                  <input className={inputClass} value={(m[k] as string | null | undefined) ?? ""} onChange={(e) => set(k, e.target.value)} />
                </Field>
              ))}
              {g.title === "Institusi" && (
                <Field label={`Tahun${mark("year")}`}>
                  <input type="number" className={inputClass} value={m.year ?? ""} onChange={(e) => set("year", e.target.value ? Number(e.target.value) : null)} />
                </Field>
              )}
            </div>
          </fieldset>
        ))}
        <fieldset className="space-y-3">
          <legend className="mb-1 text-sm font-semibold">Pembimbing & pengesah</legend>
          {sup.map((p, i) => (
            <div key={i} className="grid grid-cols-[1fr_1fr_auto] items-end gap-3">
              <Field label={`Pembimbing ${i + 1} — nama${mark(`supervisors.${i}.name`)}`}>
                <input className={inputClass} value={p.name} onChange={(e) => set("supervisors", sup.map((x, j) => (j === i ? { ...x, name: e.target.value } : x)))} />
              </Field>
              <Field label="NIP">
                <input className={inputClass} value={p.nip ?? ""} onChange={(e) => set("supervisors", sup.map((x, j) => (j === i ? { ...x, nip: e.target.value } : x)))} />
              </Field>
              <Button size="sm" variant="ghost" onClick={() => set("supervisors", sup.filter((_, j) => j !== i))} disabled={sup.length === 1}>Hapus</Button>
            </div>
          ))}
          {sup.length < 5 && <Button size="sm" onClick={() => set("supervisors", [...sup, { name: "", nip: "" }])}>+ Pembimbing</Button>}
          {person("Koordinator program studi", "program_coordinator")}
          {person("Dekan", "dean")}
        </fieldset>
        <fieldset className="space-y-3">
          <legend className="mb-1 text-sm font-semibold">Kata kunci</legend>
          <Field label="Kata kunci (Indonesia)" hint="pisahkan dengan koma"><input className={inputClass} value={kwId} onChange={(e) => setKwId(e.target.value)} /></Field>
          <Field label="Keywords (English)" hint="separate with commas"><input className={inputClass} value={kwEn} onChange={(e) => setKwEn(e.target.value)} /></Field>
        </fieldset>
        <div className="flex justify-end gap-2">
          <Button onClick={onClose}>Batal</Button>
          <Button variant="primary" onClick={save}>Simpan data</Button>
        </div>
      </div>
    </Dialog>
  );
}
