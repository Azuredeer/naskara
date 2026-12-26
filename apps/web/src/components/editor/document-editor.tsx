"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { DocContent, DocumentOut, Metadata, Section, TemplateSnapshot } from "@/lib/doc-types";
import { citationStyle, formatReferenceLine, type Reference } from "@/lib/editor/citation-format";
import { newId, plainText, walk, type SchemaDoc } from "@/lib/editor/convert";
import { locate } from "@/lib/editor/issues";
import { localDraft, type LocalDraft } from "@/lib/editor/local-draft";
import { useAutosave, type SaveStatus } from "@/lib/editor/use-autosave";
import { formatDate } from "@/lib/format";
import type { StructureItem } from "@/lib/types";
import { errorMessage, useApi } from "@/lib/use-api";
import { Button, ErrorBox, Kbd, Loading } from "../ui";
import { DocumentIdContext } from "./document-context";
import { MetadataDialog } from "./metadata-dialog";
import { RenderPanel } from "./render-panel";
import { ConflictDialog, RevisionsPanel, ValidationPanel, type GoTo } from "./panels";
import type { NumberEntry } from "./academic-context";
import type { Target } from "./academic-dialogs";
import { SectionEditor, type AcademicBase } from "./section-editor";
import { buildOutline, groupStructure, guideFor, metaFilled, type OutlineEntry, sectionTitle } from "@/lib/editor/section-guide";
import { ChapterTitle } from "./chapter-title";
import { CitedReferencesView, FloatsListView, GeneratedPageView, GuideLine, OutlineView, type CitedRef } from "./section-guide-views";
import { DocumentPreview } from "./document-preview";
import { documentProgress } from "@/lib/editor/progress";
import { AnimatePresence } from "motion/react";
import * as m from "motion/react-m";
import { Collapsible, spring } from "../motion";
import { CommandPalette, type Command } from "./command-palette";
import { ArrowLeft, CheckCircle2, ChevronRight, Circle, Maximize2, Minimize2, PanelLeft, Eye, FileCog, FileDown, History, IdCard, ListChecks, Plus, Search, X } from "lucide-react";
import { previewStyle } from "@/lib/editor/preview-style";
import { applyFormatOptions } from "@/lib/format-options";
import { EditorTour } from "../tour/tours";

type Loaded = { doc: DocumentOut; template: TemplateSnapshot; draft: LocalDraft | undefined };

export function DocumentEditor() {
  const { id } = useParams<{ id: string }>();
  const [loaded, setLoaded] = useState<Loaded>();
  const [error, setError] = useState<string>();
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let alive = true;
    Promise.all([api<DocumentOut>(`/documents/${id}`), api<TemplateSnapshot>(`/documents/${id}/template`), localDraft.get(id)])
      .then(([doc, template, draft]) => {
        if (!alive) return;
        setError(undefined);
        setLoaded({ doc, template, draft });
      })
      .catch((e) => alive && setError(errorMessage(e)));
    return () => {
      alive = false;
    };
  }, [id, attempt]);

  if (error) {
    return (
      <div className="space-y-3 p-10">
        <ErrorBox>{error}</ErrorBox>
        <Button onClick={() => setAttempt((a) => a + 1)}>Coba lagi</Button>
      </div>
    );
  }
  if (!loaded) return <Loading label="Membuka dokumen…" />;
  return (
    <DocumentIdContext value={id}>
      <Workspace key={id} {...loaded} />
    </DocumentIdContext>
  );
}

const DOT = { gray: "bg-zinc-400", green: "bg-teal", amber: "bg-amber-500", red: "bg-danger" } as const;
const PANELS = [
  { id: "preview", label: "Preview", icon: Eye },
  { id: "validation", label: "Kelengkapan", icon: ListChecks },
  { id: "revisions", label: "Riwayat", icon: History },
  { id: "render", label: "PDF", icon: FileDown },
] as const;

/** Bagian dianggap sudah ditulis bila ada teks di luar subjudul (subjudul bawaan template tidak dihitung). */
function hasText(s: Section): boolean {
  let found = false;
  walk(s.content.content, (n) => {
    if (!found && n.type !== "heading" && n.type === "paragraph" && plainText(n.content).trim()) found = true;
  });
  return found || s.content.content.some((n) => ["table", "figure", "equation"].includes(n.type));
}

function statusLabel(s: SaveStatus): { text: string; tone: "gray" | "green" | "amber" | "red" } {
  switch (s.kind) {
    case "saved":
      return { text: s.at ? `Tersimpan ${formatDate(s.at, true)}` : "Tersimpan", tone: "green" };
    case "dirty":
      return { text: "Belum disimpan…", tone: "gray" };
    case "saving":
      return { text: "Menyimpan…", tone: "gray" };
    case "retrying":
      return { text: `Gagal menyimpan, mencoba lagi (${s.attempt})`, tone: "amber" };
    case "blocked":
      return { text: s.message, tone: "amber" };
    case "invalid":
      return { text: "Ditolak server", tone: "red" };
    case "conflict":
      return { text: "Konflik versi", tone: "red" };
  }
}

function sameJson(a: unknown, b: unknown) {
  return JSON.stringify(a) === JSON.stringify(b);
}

function Workspace({ doc, template: baseTemplate, draft }: Loaded) {
  const [content, setContent] = useState<DocContent>(doc.content);
  // Pilihan format dokumen (mis. format prodi, gaya rujukan) diterapkan seperti di renderer, agar editor dan preview sama.
  const formatOptions = content.metadata.format_options;
  const template = useMemo(() => applyFormatOptions(baseTemplate, formatOptions), [baseTemplate, formatOptions]);
  const contentRef = useRef(content);
  const [activeId, setActiveId] = useState<string | undefined>(doc.content.sections[0]?.id);
  const [epoch, setEpoch] = useState(0); // naikkan untuk me-mount ulang editor setelah konten diganti dari luar
  const [panel, setPanel] = useState<"none" | "preview" | "revisions" | "validation" | "render">("none"); // kertas mendapat ruang penuh; pratinjau dibuka bila perlu
  const [metaOpen, setMetaOpen] = useState(false);
  const [palette, setPalette] = useState(false);
  const upgrade = useApi<{ available: boolean; current_version: string | null; new_version: string | null }>(`/documents/${doc.id}/template-upgrade`);
  const [upgrading, setUpgrading] = useState(false);
  const [upgradeError, setUpgradeError] = useState<string>();
  // Mode fokus: sembunyikan daftar bagian & panel samping; hanya kertas yang tampil.
  const [focusMode, setFocusMode] = useState(false);
  // Daftar bagian: otomatis disembunyikan saat preview dibuka di layar laptop agar kertas tetap lega.
  const [sidebarOpen, setSidebarOpen] = useState(true);
  // Bab yang subjudulnya dibuka/ditutup manual (bab aktif terbuka otomatis kecuali ditutup).
  const [openChapters, setOpenChapters] = useState<Set<string>>(new Set());
  const [closedChapters, setClosedChapters] = useState<Set<string>>(new Set());
  const toggleChapter = (id: string, expanded: boolean) => {
    setOpenChapters((cur) => { const n = new Set(cur); if (expanded) n.delete(id); else n.add(id); return n; });
    setClosedChapters((cur) => { const n = new Set(cur); if (expanded) n.add(id); else n.delete(id); return n; });
  };
  const [focus, setFocus] = useState<{ nodeId: string; nonce: number }>();
  const mainRef = useRef<HTMLElement>(null);
  const [pendingDraft, setPendingDraft] = useState(draft && !sameJson(draft.content, doc.content) ? draft : undefined);
  const autosave = useAutosave(doc.id, doc.head_version, doc.last_saved_at);
  const { schedule, reset, flush, headVersion, status } = autosave;
  const refs = useApi<Reference[]>("/references");
  const [numbering, setNumbering] = useState<Record<string, NumberEntry>>({});
  const savedAt = status.kind === "saved" ? status.at : null;

  // Nomor dihitung server dari konten tersimpan: muat saat dibuka & setiap kali tersimpan.
  useEffect(() => {
    if (status.kind !== "saved") return;
    let alive = true;
    api<Record<string, NumberEntry>>(`/documents/${doc.id}/numbering`).then((n) => alive && setNumbering(n)).catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [doc.id, savedAt, status.kind]);

  // Siapkan draf PDF di latar belakang setelah 1 menit tanpa mengetik (maks. sekali per 3 menit), saat tidak ada
  // yang ditunggu pengguna. Hasilnya langsung dipakai saat Unduh draf diklik, dan berkas bantunya mempercepat PDF
  // final. (Tidak dipicu saat panel PDF dibuka: akan bersaing dengan klik pengguna.)
  const lastPrefetch = useRef(0);
  const prefetchDraft = useCallback(() => {
    const now = Date.now();
    if (now - lastPrefetch.current < 180_000) return;
    lastPrefetch.current = now;
    api(`/documents/${doc.id}/renders`, { method: "POST", body: JSON.stringify({ kind: "draft", prefetch: true }) }).catch(() => undefined);
  }, [doc.id]);
  useEffect(() => {
    if (status.kind !== "saved" || !savedAt) return;
    const t = setTimeout(() => prefetchDraft(), 60_000);
    return () => clearTimeout(t);
  }, [status.kind, savedAt, prefetchDraft]);

  const targets = useMemo<Target[]>(() => {
    const out: Target[] = [];
    for (const sec of content.sections) {
      walk(sec.content.content, (n) => {
        const id = n.attrs?.id as string | undefined;
        const num = id ? numbering[id] : undefined;
        if (!num || !["table", "figure", "equation", "heading"].includes(num.kind)) return;
        const text = n.type === "equation" ? String(n.attrs?.latex_math ?? "") : n.type === "heading" ? plainText(n.content) : String(n.attrs?.caption ?? "");
        out.push({ id: id!, kind: num.kind, label: num.label, text: text.slice(0, 90) });
      });
    }
    return out;
  }, [content.sections, numbering]);

  const academic = useMemo<AcademicBase>(
    () => ({
      references: refs.data ?? [],
      reloadReferences: refs.reload,
      numbering,
      style: citationStyle(template.rules),
      equationNumberRequired: template.rules["equation.numbering_required"]?.value === true,
      equationAlign: {
        left: template.rules["equation.alignment"]?.value === "left",
        indentCm: (() => {
          const v = template.rules["equation.indent"]?.value as { amount: number; unit: string } | undefined;
          return v ? (v.unit === "mm" ? v.amount / 10 : v.unit === "pt" ? v.amount / 28.35 : v.amount) : 0;
        })(),
      },
      targets,
    }),
    [refs.data, refs.reload, numbering, template.rules, targets],
  );

  const structure = template.structure;
  const order = useMemo(() => new Map(structure.map((s, i) => [s.key, i])), [structure]);
  const maxHeading = Number(template.rules["heading.max_level"]?.value ?? 3) || 3;
  const requiredMeta = useMemo(() => {
    const present = new Set(content.sections.map((s) => s.section_key));
    return new Set(structure.filter((s) => s.kind === "generated" || present.has(s.key)).flatMap((s) => (s.requires_metadata as string[] | undefined) ?? []));
  }, [structure, content.sections]);

  const update = useCallback(
    (fn: (c: DocContent) => DocContent) => {
      const next = fn(contentRef.current);
      contentRef.current = next;
      setContent(next);
      schedule(next);
    },
    [schedule],
  );

  const replaceAll = useCallback((next: DocContent) => {
    contentRef.current = next;
    setContent(next);
    setActiveId((cur) => (next.sections.some((s) => s.id === cur) ? cur : next.sections[0]?.id));
    setEpoch((e) => e + 1);
  }, []);

  // Menuju lokasi masalah: pindah section, lalu SectionEditor menggulir & menyorot node-nya.
  const goTo = useCallback<GoTo>((target) => {
    const sectionId = locate(contentRef.current.sections, target);
    if (!sectionId) return false;
    setActiveId(sectionId);
    if (target.node_id && target.node_id !== sectionId) setFocus({ nodeId: target.node_id, nonce: Date.now() });
    else {
      setFocus(undefined);
      mainRef.current?.scrollTo({ top: 0, behavior: "smooth" });
    }
    return true;
  }, []);

  const active = content.sections.find((s) => s.id === activeId);
  const activeItem = active ? structure.find((s) => s.key === active.section_key) : undefined;
  // Halaman otomatis (sampul, pengesahan, daftar isi, ...) juga bisa dipilih: id "generated:<key>".
  const generatedItem = activeId?.startsWith("generated:") ? structure.find((s) => `generated:${s.key}` === activeId) : undefined;
  const groups = useMemo(() => groupStructure(structure), [structure]);
  const pStyle = useMemo(() => previewStyle(template.rules), [template.rules]);
  const outline = useMemo(() => buildOutline(structure, content.sections, template.rules), [structure, content.sections, template.rules]);
  const chapterLabel = useMemo(() => new Map(outline.filter((e) => e.level === 0 && e.number).map((e) => [e.sectionId, e.number])), [outline]);

  const renameHeading = useCallback(
    (e: OutlineEntry, text: string) =>
      update((c) => ({
        ...c,
        sections: c.sections.map((s) =>
          s.id !== e.sectionId
            ? s
            : { ...s, content: { ...s.content, content: s.content.content.map((n) => (n.attrs?.id === e.nodeId ? { ...n, content: text ? [{ type: "text", text }] : undefined } : n)) } },
        ),
      })),
    [update],
  );
  // Pintasan: Ctrl+S = simpan sekarang (bukan "simpan halaman" peramban), Ctrl+K = cari bagian/perintah.
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (!(e.ctrlKey || e.metaKey)) return;
      const k = e.key.toLowerCase();
      if (k === "s") { e.preventDefault(); void flush(); }
      if (k === "k") { e.preventDefault(); setPalette((o) => !o); }
      if (k === "." ) { e.preventDefault(); setFocusMode((f) => !f); }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [flush]);

  const openPanel = useCallback((next: "none" | "preview" | "revisions" | "validation" | "render") => {
    setPanel(next);
    if (next === "preview" && typeof window !== "undefined" && window.innerWidth < 1500) setSidebarOpen(false);
  }, []);

  const goOutline = useCallback((e: OutlineEntry) => goTo({ section_id: e.sectionId, node_id: e.nodeId ?? null }), [goTo]);
  const commands = useMemo<Command[]>(() => [
    ...outline.filter((e) => e.level <= 1).map((e, i) => ({
      id: `o${i}`, group: "Bagian" as const, label: [e.number, e.text].filter(Boolean).join("  "),
      run: () => (e.sectionId.startsWith("generated:") ? setActiveId(e.sectionId) : goTo({ section_id: e.sectionId, node_id: e.nodeId ?? null })),
    })),
    ...structure.filter((s) => s.kind === "generated").map((s) => ({ id: `g${s.key}`, group: "Bagian" as const, label: guideFor(s).label, hint: "otomatis", run: () => setActiveId(`generated:${s.key}`) })),
    { id: "meta", group: "Perintah" as const, label: "Isi data dokumen (judul, pembimbing, NIP, …)", run: () => setMetaOpen(true) },
    { id: "pv", group: "Perintah" as const, label: "Buka preview", run: () => openPanel("preview") },
    { id: "val", group: "Perintah" as const, label: "Periksa kelengkapan dokumen", run: () => setPanel("validation") },
    { id: "rev", group: "Perintah" as const, label: "Riwayat revisi", run: () => setPanel("revisions") },
    { id: "pdf", group: "Perintah" as const, label: "Buat PDF", run: () => setPanel("render") },
    { id: "save", group: "Perintah" as const, label: "Simpan sekarang", hint: "Ctrl+S", run: () => void flush() },
  ], [outline, structure, goTo, flush, openPanel]);
  // Progres kelompok: bagian yang sudah berisi tulisan + halaman otomatis yang datanya lengkap.
  const groupProgress = (items: StructureItem[]): [number, number] => {
    let done = 0;
    let total = 0;
    for (const item of items) {
      if (item.kind === "generated") {
        if (((item.requires_metadata as string[] | undefined) ?? []).length === 0) continue;
        total += 1;
        if (missingMeta(item) === 0) done += 1;
      } else {
        for (const sec of content.sections.filter((x) => x.section_key === item.key)) {
          total += 1;
          if (hasText(sec)) done += 1;
        }
      }
    }
    return [done, total];
  };
  // Referensi yang dikutip di seluruh dokumen + bagian tempat mengutipnya (untuk halaman Daftar pustaka).
  const citedRefs = useMemo<CitedRef[]>(() => {
    const byId = new Map<string, CitedRef>();
    for (const sec of content.sections) {
      const item = structure.find((x) => x.key === sec.section_key);
      const label = [chapterLabel.get(sec.id), item ? guideFor(item).label : sec.section_key].filter(Boolean).join(" ");
      walk(sec.content.content, (n) => {
        if (n.type !== "citation") return;
        for (const id of (n.attrs?.reference_ids as string[] | undefined) ?? []) {
          const ref = (refs.data ?? []).find((r) => r.id === id);
          const entry = byId.get(id) ?? { id, line: ref ? formatReferenceLine(ref) : null, places: [] };
          if (!entry.places.some((p) => p.sectionId === sec.id)) entry.places.push({ sectionId: sec.id, label });
          byId.set(id, entry);
        }
      });
    }
    return [...byId.values()].sort((a, b) => (a.line ?? "").localeCompare(b.line ?? "", "id"));
  }, [content.sections, structure, chapterLabel, refs.data]);
  const progress = useMemo(() => documentProgress(structure, content.sections, content.metadata as Record<string, unknown>), [structure, content.sections, content.metadata]);
  const missingMeta = (item: StructureItem) => ((item.requires_metadata as string[] | undefined) ?? []).filter((p) => !metaFilled(content.metadata as Record<string, unknown>, p)).length;

  const onSectionChange = useCallback(
    (sectionId: string, doc: SchemaDoc) =>
      update((c) => ({ ...c, sections: c.sections.map((s) => (s.id === sectionId ? { ...s, content: doc } : s)) })),
    [update],
  );

  function addSection(item: StructureItem) {
    const section: Section = {
      id: newId("s"),
      section_key: item.key,
      title: item.title_locked ? (item.title ?? null) : item.render_as === "appendix" ? "" : (item.title ?? null),
      content: { type: "doc", content: [{ type: "paragraph", attrs: { id: newId("p") } }] },
    };
    update((c) => {
      const idx = order.get(item.key) ?? 0;
      let pos = c.sections.length;
      for (let i = 0; i < c.sections.length; i++) {
        if ((order.get(c.sections[i].section_key) ?? 0) > idx) {
          pos = i;
          break;
        }
      }
      return { ...c, sections: [...c.sections.slice(0, pos), section, ...c.sections.slice(pos)] };
    });
    setActiveId(section.id);
  }

  function removeSection(s: Section) {
    if (!confirm(`Hapus bagian "${s.title || s.section_key}" beserta isinya? Isi lama masih ada di riwayat revisi.`)) return;
    update((c) => ({ ...c, sections: c.sections.filter((x) => x.id !== s.id) }));
    if (activeId === s.id) setActiveId(content.sections.find((x) => x.id !== s.id)?.id);
  }

  const st = statusLabel(status);

  async function doUpgrade() {
    setUpgrading(true);
    setUpgradeError(undefined);
    try {
      if (!(await flush())) throw new Error("Perubahan terakhir belum tersimpan; tunggu status Tersimpan lalu coba lagi.");
      await api(`/documents/${doc.id}/template-upgrade`, { method: "POST", body: JSON.stringify({ base_version: headVersion() }) });
      window.location.reload();   // muat ulang dengan aturan & halaman versi baru
    } catch (e) {
      setUpgradeError(errorMessage(e));
      setUpgrading(false);
    }
  }

  return (
    <div className="flex min-h-0 flex-1 flex-col">
      <div className="flex flex-wrap items-center gap-3 border-b border-border bg-surface px-4 py-2">
        <button type="button" onClick={() => setSidebarOpen((o) => !o)} aria-pressed={sidebarOpen} title={sidebarOpen ? "Sembunyikan daftar bagian" : "Tampilkan daftar bagian"}
          className="inline-flex h-8 items-center gap-1.5 rounded-md border border-border px-2 text-xs font-medium hover:bg-subtle">
          <PanelLeft aria-hidden className="size-4" /> Bagian
        </button>
        <Link href="/dashboard" aria-label="Kembali ke daftar dokumen" title="Kembali ke daftar dokumen"
          className="grid size-8 place-items-center rounded-md text-muted hover:bg-subtle hover:text-foreground">
          <ArrowLeft aria-hidden className="size-4" />
        </Link>
        <div className="min-w-0 flex-1">
          <p className="truncate font-display text-[1.02rem] font-semibold leading-tight">{content.metadata.title || "(tanpa judul)"}</p>
          <p className="truncate text-xs text-muted">
            {doc.template_name} · v{doc.template_version}
            {template.template.is_dummy && " · DUMMY"}
          </p>
        </div>
        <button type="button" data-tour="progress" onClick={() => setPanel("validation")} title={`Bagian ${progress.sections_written}/${progress.sections_total} ditulis · Data ${progress.data_filled}/${progress.data_total} terisi — klik untuk melihat yang kurang`}
          className="hidden items-center gap-2 rounded-full border border-border bg-surface px-2.5 py-1 text-xs font-semibold shadow-card md:inline-flex">
          <span className="relative block h-1.5 w-16 overflow-hidden rounded-full bg-subtle">
            <span className={`absolute inset-y-0 left-0 ${progress.percent === 100 ? "bg-teal" : "bg-accent"}`} style={{ width: `${progress.percent}%` }} />
          </span>
          Lengkap {progress.percent}%
        </button>
        <span role="status" aria-live="polite" className="inline-flex items-center gap-1.5 text-xs text-muted" title={st.text}>
          <span aria-hidden className={`size-2 rounded-full ${DOT[st.tone]} ${status.kind === "saving" ? "animate-pulse" : ""}`} />
          <span className="max-w-56 truncate">{st.text}</span>
        </span>
        <button type="button" onClick={() => setPalette(true)} title="Cari bagian atau perintah (Ctrl+K)"
          className="hidden h-8 items-center gap-2 rounded-md border border-border bg-surface px-2.5 text-xs text-muted shadow-card hover:bg-subtle lg:inline-flex">
          <Search aria-hidden className="size-3.5" /> Cari… <Kbd>Ctrl K</Kbd>
        </button>
        <Button size="sm" variant={focusMode ? "primary" : "ghost"} icon={focusMode ? Minimize2 : Maximize2} aria-pressed={focusMode}
          title="Mode fokus: hanya kertas yang tampil (Ctrl+.)" onClick={() => setFocusMode((f) => !f)}>
          {focusMode ? "Keluar fokus" : "Fokus"}
        </Button>
        <Button size="sm" icon={IdCard} data-tour="metadata" onClick={() => setMetaOpen(true)}>Data dokumen</Button>
        <div role="group" aria-label="Panel samping" className="inline-flex rounded-md border border-border bg-subtle/70 p-0.5">
          {PANELS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              aria-pressed={panel === id}
              data-tour={`panel-${id}`}
              onClick={() => openPanel(panel === id ? "none" : id)}
              className={`inline-flex h-7 items-center gap-1.5 rounded px-2.5 text-xs font-medium transition-colors ${panel === id ? "bg-surface text-accent shadow-card" : "text-muted hover:text-foreground"}`}
            >
              <Icon aria-hidden className="size-3.5" />
              {label}
            </button>
          ))}
        </div>
      </div>

      {upgrade.data?.available && (
        <div role="note" className="flex flex-wrap items-center gap-3 border-b border-border bg-accent-soft px-5 py-2 text-sm">
          <span>
            Versi template baru tersedia (<b>v{upgrade.data.new_version}</b>, saat ini v{upgrade.data.current_version}). Isi tulisan tetap;
            format halaman mengikuti pembaruan. Keadaan sekarang disimpan di Riwayat.
          </span>
          <Button size="sm" variant="primary" disabled={upgrading} onClick={doUpgrade}>{upgrading ? "Memperbarui…" : "Perbarui sekarang"}</Button>
          {upgradeError && <span className="text-danger">{upgradeError}</span>}
        </div>
      )}
      {pendingDraft && (
        <div className="border-b border-amber-200 bg-amber-50 px-5 py-2 text-sm text-amber-900">
          Ada perubahan yang belum tersimpan di perangkat ini ({formatDate(pendingDraft.savedAt, true)}).{" "}
          <button
            type="button"
            className="font-medium underline"
            onClick={() => {
              replaceAll(pendingDraft.content);
              schedule(pendingDraft.content);
              setPendingDraft(undefined);
            }}
          >
            Pulihkan
          </button>{" "}
          ·{" "}
          <button type="button" className="underline" onClick={() => { void localDraft.remove(doc.id); setPendingDraft(undefined); }}>Buang</button>
        </div>
      )}
      {status.kind === "invalid" && (
        <div className="border-b border-danger/30 bg-danger/5 px-5 py-2 text-sm text-danger">
          Perubahan terakhir ditolak server: {status.details.slice(0, 3).join("; ")}
        </div>
      )}

      <div className="flex min-h-0 flex-1">
        <nav aria-label="Bagian dokumen" data-tour="sections" hidden={focusMode || !sidebarOpen} className="w-64 shrink-0 overflow-y-auto border-r border-border bg-surface px-2 py-3 text-sm">
          {groups.map((g) => {
            const [done, total] = groupProgress(g.items);
            return (
            <Collapsible
              key={g.id}
              className="mb-2"
              storageKey={`usk.sidebar.${g.id}`}
              title={g.label}
              meta={total > 0 && (
                <span className={`rounded-full px-1.5 py-px text-[10px] font-semibold tabular-nums ${done === total ? "bg-emerald-50 text-teal" : "bg-subtle text-muted"}`}
                  title={`${done} dari ${total} selesai`}>
                  {done}/{total}
                </span>
              )}
            >
              {g.items.map((item) => {
                const guide = guideFor(item, template.rules);
                if (item.kind === "generated") {
                  const id = `generated:${item.key}`;
                  const miss = missingMeta(item);
                  return (
                    <button
                      key={item.key}
                      type="button"
                      onClick={() => { setActiveId(id); setFocus(undefined); }}
                      aria-current={id === activeId ? "true" : undefined}
                      title="Dibuat otomatis — klik untuk melihat penjelasan dan data yang dibutuhkan"
                      className={`flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-left ${id === activeId ? "bg-accent-soft font-medium text-accent" : "text-muted hover:bg-subtle"}`}
                    >
                      <FileCog aria-hidden className="size-3.5 shrink-0 opacity-70" />
                      <span className="flex-1 truncate">{guide.label}</span>
                      {miss > 0 ? (
                        <span className="rounded-full bg-amber-100 px-1.5 text-[11px] font-semibold text-amber-800" aria-label={`${miss} data belum diisi`} title={`${miss} data belum diisi`}>{miss}</span>
                      ) : (
                        <span className="text-[11px] text-faint">otomatis</span>
                      )}
                    </button>
                  );
                }
                const secs = content.sections.filter((s) => s.section_key === item.key);
                const max = (item.max as number | null | undefined) ?? (item.repeatable ? null : 1);
                const min = Math.max((item.min as number | undefined) ?? 0, item.required ? 1 : 0);
                const canAdd = max === null || secs.length < max;
                return (
                  <div key={item.key}>
                    {secs.map((s, i) => {
                      const num = chapterLabel.get(s.id);
                      const name = item.render_as === "chapter" ? (s.title && s.title !== item.title ? s.title : guide.label) : item.title_locked ? guide.label : s.title || `${guide.label} ${secs.length > 1 ? i + 1 : ""}`.trim();
                      const subs = item.render_as === "chapter" ? outline.filter((e) => e.sectionId === s.id && e.level >= 1 && e.level <= 2) : [];
                      const expanded = subs.length > 0 && (openChapters.has(s.id) || (s.id === activeId && !closedChapters.has(s.id)));
                      return (
                        <div key={s.id}>
                        <div className="group flex items-center">
                          <button
                            type="button"
                            onClick={() => { setActiveId(s.id); setFocus(undefined); }}
                            aria-current={s.id === activeId ? "true" : undefined}
                            className={`flex min-w-0 flex-1 items-center gap-1.5 rounded-md px-2 py-1.5 text-left ${s.id === activeId ? "bg-accent-soft font-medium text-accent" : "hover:bg-subtle"}`}
                          >
                            {hasText(s) ? (
                              <CheckCircle2 aria-hidden className="size-3.5 shrink-0 text-teal" />
                            ) : (
                              <Circle aria-hidden className="size-3.5 shrink-0 text-border-strong" />
                            )}
                            <span className="truncate">
                              {num && <span className="text-xs text-muted">{num} </span>}
                              {name || "(tanpa judul)"}
                            </span>
                          </button>
                          {subs.length > 0 && (
                            <button type="button" aria-expanded={expanded} aria-label={`${expanded ? "Sembunyikan" : "Tampilkan"} subjudul ${num ?? ""} ${name}`.replace(/\s+/g, " ")}
                              title={expanded ? "Sembunyikan subjudul" : "Tampilkan subjudul"}
                              onClick={() => toggleChapter(s.id, expanded)}
                              className="grid size-7 shrink-0 place-items-center rounded-md text-muted hover:bg-subtle hover:text-foreground">
                              <m.span animate={{ rotate: expanded ? 90 : 0 }} transition={spring} className="grid place-items-center"><ChevronRight aria-hidden className="size-3.5" /></m.span>
                            </button>
                          )}
                          {secs.length > min && (
                            <button type="button" aria-label={`Hapus ${s.title || guide.label}`} title="Hapus bagian" className="invisible grid size-7 place-items-center rounded-md text-muted hover:bg-red-50 hover:text-danger group-hover:visible focus-visible:visible" onClick={() => removeSection(s)}><X aria-hidden className="size-3.5" /></button>
                          )}
                        </div>
                        <AnimatePresence initial={false}>
                          {expanded && (
                            <m.ul
                              key="subs"
                              aria-label={`Subjudul ${name}`}
                              initial={{ height: 0, opacity: 0 }}
                              animate={{ height: "auto", opacity: 1 }}
                              exit={{ height: 0, opacity: 0 }}
                              transition={spring}
                              className="ml-[1.1rem] overflow-hidden border-l border-border pl-1.5"
                            >
                              {subs.map((e, k) => (
                                <li key={e.nodeId ?? k}>
                                  <button type="button" onClick={() => goOutline(e)}
                                    className="flex w-full items-baseline gap-1.5 truncate rounded-md px-2 py-1 text-left text-[13px] text-muted hover:bg-subtle hover:text-foreground"
                                    style={{ paddingLeft: `${0.5 + (e.level - 1) * 0.75}rem` }}>
                                    <span className="shrink-0 text-[11px] tabular-nums">{(e.nodeId && numbering[e.nodeId]?.number) || e.number}</span>
                                    <span className="truncate">{e.text || "(subjudul kosong)"}</span>
                                  </button>
                                </li>
                              ))}
                            </m.ul>
                          )}
                        </AnimatePresence>
                        </div>
                      );
                    })}
                    {canAdd && (secs.length === 0 || item.repeatable) && (
                      <button type="button" className="flex w-full items-center gap-1.5 rounded-md px-2 py-1.5 text-left text-xs font-medium text-accent hover:bg-subtle" onClick={() => addSection(item)}>
                        <Plus aria-hidden className="size-3.5" /> {secs.length ? "Tambah" : ""} {guide.label}
                      </button>
                    )}
                  </div>
                );
              })}
            </Collapsible>
            );
          })}
        </nav>

        <main ref={mainRef} className="min-w-0 flex-1 overflow-y-auto bg-desk px-4 pb-10 pt-1 sm:px-8">
          {generatedItem ? (
            <div className="mx-auto max-w-3xl space-y-4 pt-6">
              <GeneratedPageView item={generatedItem} guide={guideFor(generatedItem, template.rules)} metadata={content.metadata} onOpenMetadata={() => setMetaOpen(true)} />
              {(generatedItem.source === "list_of_tables" || generatedItem.source === "list_of_figures") && (
                <FloatsListView
                  kind={generatedItem.source === "list_of_tables" ? "table" : "figure"}
                  items={targets.filter((t) => t.kind === (generatedItem.source === "list_of_tables" ? "table" : "figure")).map((t) => ({ id: t.id, label: t.label, text: t.text }))}
                  onGo={(id) => goTo({ node_id: id, section_id: null })}
                />
              )}
              {generatedItem.source === "bibliography" && <CitedReferencesView items={citedRefs} onGo={(id) => goTo({ section_id: id, node_id: null })} />}
              {generatedItem.source === "toc" && <OutlineView entries={outline} numbering={numbering} onGo={goOutline} onRename={renameHeading} />}
            </div>
          ) : active && activeItem ? (
            <div className="mx-auto max-w-[50rem] pb-24">
              <SectionEditor
                key={`${active.id}-${epoch}`}
                label={activeItem.title ?? active.title ?? "Isi bagian"}
                content={active.content}
                maxHeadingLevel={maxHeading}
                academic={academic}
                focus={focus}
                onChange={(d) => onSectionChange(active.id, d)}
                header={
                  <header className="mb-2 text-center">
                    {(numbering[active.id]?.label || chapterLabel.get(active.id)) && (
                      <p className="font-display text-sm font-semibold tracking-[0.2em] text-muted">{numbering[active.id]?.label ?? chapterLabel.get(active.id)}</p>
                    )}
                    {activeItem.render_as === "chapter" ? (
                      <ChapterTitle
                        key={active.id}
                        value={sectionTitle(activeItem, active)}
                        templateTitle={activeItem.title ?? ""}
                        onChange={(title) => update((c) => ({ ...c, sections: c.sections.map((s) => (s.id === active.id ? { ...s, title } : s)) }))}
                      />
                    ) : activeItem.title_locked ? (
                      <h1 className="mt-1 font-display text-[1.6rem] font-semibold uppercase leading-snug tracking-wide">{activeItem.title}</h1>
                    ) : (
                      <input
                        aria-label="Judul bagian"
                        className="mt-1 w-full rounded-lg border border-transparent bg-transparent px-2 py-1 text-center font-display text-[1.5rem] font-semibold outline-none placeholder:text-muted/60 hover:border-border focus:border-accent"
                        placeholder={activeItem.render_as === "appendix" ? "Judul lampiran" : "Judul bagian"}
                        value={active.title ?? ""}
                        onChange={(e) => update((c) => ({ ...c, sections: c.sections.map((s) => (s.id === active.id ? { ...s, title: e.target.value } : s)) }))}
                      />
                    )}
                    <div className="mt-3">
                      <GuideLine guide={guideFor(activeItem, template.rules)} keywords={activeItem.render_as === "abstract"} onOpenMetadata={() => setMetaOpen(true)} />
                    </div>
                  </header>
                }
              />
            </div>
          ) : (
            <p className="text-muted">Pilih bagian di sebelah kiri.</p>
          )}
        </main>

        {panel !== "none" && !focusMode && (
          <aside className={`${panel === "preview" ? "w-[min(46rem,44vw)]" : "w-80"} shrink-0 overflow-y-auto border-l border-border bg-surface p-4`}>
            <div className="mb-3 flex items-center justify-between gap-2">
              <h2 className="font-semibold">{panel === "preview" ? "Preview" : panel === "revisions" ? "Riwayat revisi" : panel === "render" ? "PDF" : "Kelengkapan dokumen"}</h2>
              <button type="button" onClick={() => setPanel("none")} aria-label="Tutup panel" title="Tutup panel"
                className="grid size-7 place-items-center rounded-md text-muted hover:bg-subtle hover:text-foreground">
                <X aria-hidden className="size-4" />
              </button>
            </div>
            {panel === "preview" ? (
              <DocumentPreview
                structure={structure}
                sections={content.sections}
                metadata={content.metadata}
                rules={template.rules}
                style={pStyle}
                numbering={numbering}
                references={refs.data ?? []}
                citation={academic.style}
                documentId={doc.id}
                outline={outline}
                targets={targets}
                chapterLabel={chapterLabel}
                activeId={activeId}
                onOpen={(id) => { setActiveId(id); setFocus(undefined); }}
              />
            ) : panel === "render" ? (
              <RenderPanel documentId={doc.id} flush={flush} onShowCompleteness={() => setPanel("validation")} onGoTo={goTo} />
            ) : panel === "revisions" ? (
              <RevisionsPanel
                documentId={doc.id}
                flush={flush}
                headVersion={headVersion}
                onRestored={(d) => {
                  replaceAll(d.content);
                  reset(d.head_version, d.last_saved_at, false);
                }}
              />
            ) : (
              <ValidationPanel documentId={doc.id} flush={flush} onGoTo={goTo} onOpenMetadata={() => setMetaOpen(true)} />
            )}
          </aside>
        )}
      </div>

      <CommandPalette open={palette} onClose={() => setPalette(false)} commands={commands} />
      <EditorTour />
      <MetadataDialog
        key={metaOpen ? "open" : "closed"}
        open={metaOpen}
        metadata={content.metadata}
        required={requiredMeta}
        options={baseTemplate.options}
        onClose={() => setMetaOpen(false)}
        onSave={(m: Metadata) => {
          update((c) => ({ ...c, metadata: m }));
          setMetaOpen(false);
        }}
      />
      <ConflictDialog
        open={status.kind === "conflict"}
        onUseServer={() => {
          if (status.kind !== "conflict") return;
          replaceAll(status.serverContent);
          reset(status.serverVersion, null, false);
        }}
        onKeepMine={async () => {
          if (status.kind !== "conflict") return;
          // Catat versi server di riwayat sebelum ditimpa.
          await api(`/documents/${doc.id}/revisions`, { method: "POST" }).catch(() => undefined);
          reset(status.serverVersion, null, true);
        }}
      />
    </div>
  );
}
