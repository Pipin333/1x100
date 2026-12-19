/// <reference types="vite/client" />
import { getDocument, GlobalWorkerOptions, type PDFDocumentProxy } from "pdfjs-dist";
import worker from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { groupLabels, detectRooms, type DraftRoom } from "./planRooms";

GlobalWorkerOptions.workerSrc = worker;
export interface PlanSource {
  document: PDFDocumentProxy;
  filename: string;
  sha256: string;
  detected: DraftRoom[];
  emptyPages: number[];
}

/** Mantiene separados los rótulos alineados horizontalmente en distintas piezas. */
async function readLabels(document: PDFDocumentProxy, page: number) {
  const sheet = await document.getPage(page);
  const content = await sheet.getTextContent();
  const lines = groupLabels(content.items.filter(item => "str" in item), page);
  sheet.cleanup();
  return lines;
}

/** Solo lee la capa textual local. No ejecuta acciones, enlaces ni formularios del PDF. */
export async function readPlan(file: File, progress: (n:number, total:number) => void): Promise<PlanSource> {
  if (file.size > 20 * 1024 * 1024) throw new Error("El PDF supera 20 MB. Separa las láminas de esta unidad.");
  const pdfBytes = await file.arrayBuffer();
  if (!new TextDecoder().decode(pdfBytes.slice(0,1024)).includes("%PDF-")) throw new Error("Selecciona un archivo PDF válido.");
  if (!crypto.subtle) throw new Error("Abre Águila con HTTPS o localhost para verificar el plano.");
  const digest = await crypto.subtle.digest("SHA-256", pdfBytes);
  const sha256 = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2,"0")).join("");
  const job = getDocument({data:pdfBytes, stopAtErrors:true, maxImageSize:16_000_000});
  try {
    const document = await job.promise;
    if (document.numPages > 40) throw new Error("El plano supera 40 páginas. Separa las láminas por unidad.");
    const detected: DraftRoom[] = [];
    const emptyPages: number[] = [];
    for (let page = 1; page <= document.numPages; page++) {
      progress(page,document.numPages);
      const lines = await readLabels(document, page);
      if (!lines.length) emptyPages.push(page);
      detected.push(...detectRooms(lines));
      if (detected.length > 100) throw new Error("Más de 100 recintos. Importa solo el plano de una unidad.");
    }
    return {document, filename:file.name, sha256, detected, emptyPages};
  } catch (error) {
    await job.destroy();
    if (error instanceof Error && error.name === "PasswordException") {
      throw new Error("PDF protegido. Usa una copia autorizada sin contraseña.");
    }
    if (error instanceof Error && error.name === "Error") throw error;
    throw new Error("No pudimos leer este PDF. Revisa el archivo o elige otro.");
  }
}
