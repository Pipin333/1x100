import { fingerprint } from "./tapSpectrum";

export interface TapCaptureResult {
  wavBlob: Blob;
  profile: number[];
  rate: number;
  message: string;
  comparison?: "SIMILAR" | "DIFFERENT" | "NO_REFERENCE";
  referenceId?: string;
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

export async function recordTap3Seconds(): Promise<TapCaptureResult> {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error("Usa HTTPS o localhost para grabar.");
  const ctx = new AudioContext();
  let stream: MediaStream | undefined;
  try {
    await ctx.resume();
    stream = await navigator.mediaDevices.getUserMedia({
      audio: { echoCancellation: false, noiseSuppression: false, autoGainControl: false }
    });
    const source = ctx.createMediaStreamSource(stream);
    const recorder = ctx.createScriptProcessor(2048, 1, 1);
    const chunks: Float32Array[] = [];
    recorder.onaudioprocess = e => chunks.push(e.inputBuffer.getChannelData(0).slice());
    source.connect(recorder);
    recorder.connect(ctx.destination);
    await new Promise(resolve => setTimeout(resolve, 3000));
    recorder.disconnect();
    source.disconnect();
    const samples = new Float32Array(chunks.reduce((n, c) => n + c.length, 0));
    let offset = 0;
    for (const c of chunks) { samples.set(c, offset); offset += c.length; }
    const profile = fingerprint(samples, ctx.sampleRate);
    if (!profile) throw new Error("Audio inconcluso. Repite tres golpes separados y parejos en un entorno silencioso.");
    return { wavBlob: encodeWavPcm16(samples, ctx.sampleRate), profile, rate: ctx.sampleRate,
      message: "Tres golpes registrados." };
  } finally {
    stream?.getTracks().forEach(t => t.stop());
    await ctx.close();
  }
}
