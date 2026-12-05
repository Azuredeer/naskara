// Konteks umpan balik: job render terakhir per dokumen (sessionStorage, hanya tab ini).
const key = (documentId: string) => `usk:last-render:${documentId}`;

export function rememberRenderJob(documentId: string, jobId: string): void {
  try {
    sessionStorage.setItem(key(documentId), jobId);
  } catch {
    /* mode privat / storage penuh: konteks opsional */
  }
}

export function lastRenderJob(documentId: string): string | undefined {
  try {
    return sessionStorage.getItem(key(documentId)) ?? undefined;
  } catch {
    return undefined;
  }
}

/** Id dokumen dari path editor (/documents/{uuid}). */
export function documentIdFromPath(path: string): string | undefined {
  return path.match(/^\/documents\/([0-9a-f-]{36})(?:\/|$)/i)?.[1];
}
