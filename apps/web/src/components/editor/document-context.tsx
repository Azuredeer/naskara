"use client";

import { createContext, use } from "react";

export const DocumentIdContext = createContext<string>("");

export function useDocumentId(): string {
  return use(DocumentIdContext);
}

export function assetUrl(documentId: string, assetId: string): string {
  return `/api/v1/documents/${documentId}/assets/${assetId}/file`;
}
