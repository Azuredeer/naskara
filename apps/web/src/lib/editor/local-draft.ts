// Cadangan lokal (IndexedDB) untuk perubahan yang belum tersimpan di server (ADR-009).
import type { DocContent } from "../doc-types";

const DB_NAME = "usk-academic-writer";
const STORE = "drafts";

export type LocalDraft = { documentId: string; baseVersion: number; content: DocContent; savedAt: string };

function open(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(DB_NAME, 1);
    req.onupgradeneeded = () => req.result.createObjectStore(STORE, { keyPath: "documentId" });
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

async function run<T>(mode: IDBTransactionMode, fn: (s: IDBObjectStore) => IDBRequest<T>): Promise<T | undefined> {
  if (typeof indexedDB === "undefined") return undefined;
  try {
    const db = await open();
    return await new Promise<T>((resolve, reject) => {
      const req = fn(db.transaction(STORE, mode).objectStore(STORE));
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  } catch {
    return undefined; // mode privat / kuota penuh: cadangan lokal dilewati, server tetap sumber utama
  }
}

export const localDraft = {
  get: (id: string) => run<LocalDraft>("readonly", (s) => s.get(id) as IDBRequest<LocalDraft>),
  put: (d: LocalDraft) => run("readwrite", (s) => s.put(d)),
  remove: (id: string) => run("readwrite", (s) => s.delete(id)),
};
