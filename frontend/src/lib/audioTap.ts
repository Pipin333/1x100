export interface TapCaptureResult {
  wavBlob: Blob;
  classification: "HOLLOW_SUSPECTED" | "SOLID_LIKELY" | "INCONCLUSIVE_NOISE";
  lowBandRatio: number;
  centroidHz: number;
  rms: number;
  clipping: boolean;
  message: string;
}

function encodeWavPcm16(samples: Float32Array, sampleRate: number): Blob {
  const buffer = new ArrayBuffer(44 + samples.length * 2);
  const view = new DataView(buffer);
  const writeStr = (off: number, s: string) => {
    for (let i = 0; i < s.length; i++) view.setUint8(off + i, s.charCodeAt(i));
  };
  writeStr(0, "RIFF");
  view.setUint32(4, 36 + samples.length * 2, true);
  writeStr(8, "WAVE");
  writeStr(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, 1, true); // mono
  view.setUint32(24, sampleRate, true);
  view.setUint32(28, sampleRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, "data");
  view.setUint32(40, samples.length * 2, true);
  let off = 44;
  for (let i = 0; i < samples.length; i++, off += 2) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    view.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7fff, true);
  }
  return new Blob([buffer], { type: "audio/wav" });
}

function downsampleTo16k(input: Float32Array, fromRate: number): Float32Array {
  const targetRate = 16000;
  if (fromRate === targetRate) return input;
  const ratio = fromRate / targetRate;
  const outLen = Math.max(1, Math.floor(input.length / ratio));
  const out = new Float32Array(outLen);
  for (let i = 0; i < outLen; i++) {
    out[i] = input[Math.min(input.length - 1, Math.floor(i * ratio))];
  }
  return out;
}

/** Captura 3 segundos de audio PCM 16 kHz mono compatible con acoustic.py. */
export async function recordTap3Seconds(): Promise<TapCaptureResult> {
  if (!navigator.mediaDevices?.getUserMedia) {
    throw new Error("El navegador no permite captura de micrófono (usa HTTPS o localhost).");
  }
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const audioCtx = new AudioContext();
  const source = audioCtx.createMediaStreamSource(stream);
  const processor = audioCtx.createScriptProcessor(4096, 1, 1);
  const chunks: Float32Array[] = [];

  await new Promise<void>((resolve) => {
    processor.onaudioprocess = (e) => {
      chunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
    };
    source.connect(processor);
    processor.connect(audioCtx.destination);
    setTimeout(() => {
      processor.disconnect();
      source.disconnect();
      stream.getTracks().forEach((t) => t.stop());
      resolve();
    }, 3000);
  });

  const totalLen = chunks.reduce((acc, c) => acc + c.length, 0);
  const merged = new Float32Array(totalLen);
  let offset = 0;
  for (const c of chunks) {
    merged.set(c, offset);
    offset += c.length;
  }
  const pcm16k = downsampleTo16k(merged, audioCtx.sampleRate);
  await audioCtx.close();

  let sumSq = 0;
  let clipped = 0;
  for (let i = 0; i < pcm16k.length; i++) {
    const scaled = pcm16k[i] * 32767;
    sumSq += scaled * scaled;
    if (Math.abs(scaled) >= 32700) clipped++;
  }
  const rms = Math.sqrt(sumSq / Math.max(1, pcm16k.length));
  const clipping = clipped / Math.max(1, pcm16k.length) > 0.01;
  const wavBlob = encodeWavPcm16(pcm16k, 16000);

  if (clipping) {
    return {
      wavBlob,
      classification: "INCONCLUSIVE_NOISE",
      lowBandRatio: 0,
      centroidHz: 0,
      rms: Number(rms.toFixed(1)),
      clipping: true,
      message: "Audio saturado. Aleja el celular 20-30 cm y repite.",
    };
  }
  if (rms < 250) {
    return {
      wavBlob,
      classification: "INCONCLUSIVE_NOISE",
      lowBandRatio: 0,
      centroidHz: 0,
      rms: Number(rms.toFixed(1)),
      clipping: false,
      message: "Señal insuficiente o silencio. Golpea la cerámica con firmeza y repite.",
    };
  }

  return {
    wavBlob,
    classification: "INCONCLUSIVE_NOISE",
    lowBandRatio: 0,
    centroidHz: 0,
    rms: Number(rms.toFixed(1)),
    clipping: false,
    message: "Audio WAV 16 kHz guardado en el equipo. El análisis FFT completo se confirma al sincronizar con el servidor.",
  };
}
