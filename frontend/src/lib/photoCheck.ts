export interface ClientPhotoCheck {
  blob: Blob;
  previewUrl: string;
  sizeBytes: number;
  sharpness: number;
  brightness: number;
  isAcceptable: boolean;
  issues: string[];
}

/** Comprime a JPEG < 150 KB y evalúa brillo y nitidez por Laplaciano 2D en cliente. */
export async function processAndCheckPhoto(file: File, maxBytes = 153600): Promise<ClientPhotoCheck> {
  const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
  const maxDim = 1280;
  let w = bitmap.width;
  let h = bitmap.height;
  if (w > maxDim || h > maxDim) {
    const scale = maxDim / Math.max(w, h);
    w = Math.max(1, Math.round(w * scale));
    h = Math.max(1, Math.round(h * scale));
  }

  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  const ctx = canvas.getContext("2d");
  if (!ctx) throw new Error("Canvas 2D no disponible.");
  ctx.drawImage(bitmap, 0, 0, w, h);

  // Medir nitidez/brillo en copia reducida para velocidad en celular gama media-baja.
  const qw = Math.min(320, w);
  const qh = Math.max(3, Math.round((h / w) * qw));
  const qCanvas = document.createElement("canvas");
  qCanvas.width = qw;
  qCanvas.height = qh;
  const qCtx = qCanvas.getContext("2d");
  if (!qCtx) throw new Error("Canvas de análisis no disponible.");
  qCtx.drawImage(canvas, 0, 0, qw, qh);
  const { data } = qCtx.getImageData(0, 0, qw, qh);
  const gray = new Float32Array(qw * qh);
  let sumB = 0;
  for (let i = 0; i < qw * qh; i++) {
    const g = 0.299 * data[i * 4] + 0.587 * data[i * 4 + 1] + 0.114 * data[i * 4 + 2];
    gray[i] = g;
    sumB += g;
  }
  const brightness = sumB / (qw * qh);

  let sumLap = 0;
  let sumLap2 = 0;
  let count = 0;
  for (let y = 1; y < qh - 1; y++) {
    for (let x = 1; x < qw - 1; x++) {
      const idx = y * qw + x;
      const lap = gray[idx - qw] + gray[idx + qw] + gray[idx - 1] + gray[idx + 1] - 4 * gray[idx];
      sumLap += lap;
      sumLap2 += lap * lap;
      count++;
    }
  }
  const meanLap = count > 0 ? sumLap / count : 0;
  const sharpness = count > 0 ? sumLap2 / count - meanLap * meanLap : 0;

  const issues: string[] = [];
  if (sharpness < 25) issues.push(`Baja nitidez (${sharpness.toFixed(1)} < 25)`);
  if (brightness < 30) issues.push(`Muy oscura (${brightness.toFixed(1)} < 30)`);
  if (brightness > 245) issues.push(`Sobreexpuesta (${brightness.toFixed(1)} > 245)`);

  let blob: Blob | null = null;
  for (const quality of [0.8, 0.65, 0.5, 0.35]) {
    blob = await new Promise<Blob | null>((res) => canvas.toBlob(res, "image/jpeg", quality));
    if (blob && blob.size <= maxBytes) break;
  }
  if (!blob) throw new Error("No se pudo comprimir la fotografía.");

  return {
    blob,
    previewUrl: URL.createObjectURL(blob),
    sizeBytes: blob.size,
    sharpness: Number(sharpness.toFixed(1)),
    brightness: Number(brightness.toFixed(1)),
    isAcceptable: issues.length === 0,
    issues,
  };
}
