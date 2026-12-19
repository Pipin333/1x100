// Perfil experimental de impactos. La distancia espectral no certifica adherencia.
const N = 2048;
const edges = [150, 300, 600, 1000, 1500, 2200, 3200, 4400, 6000, 8000, 11000, 15000, 19000];
const DISTANCE_LIMIT = 0.25;
const AMBIGUOUS_MARGIN = 0.02; // experimental, pendiente de ensayo físico
const MIN_SNR_DB = 12;

/** El flujo de captura muestra este motivo y conserva pendiente el control. */
export class TapInconclusiveError extends Error {
  readonly state = "INCONCLUSIVE";
  constructor(reason: string) {
    super(`Audio inconcluso: ${reason}. Repite la captura.`);
    this.name = "TapInconclusiveError";
  }
}

function validProfile(profile: number[]): boolean {
  return Array.isArray(profile) && profile.length === edges.length - 1 &&
    Array.from(profile).every(value => Number.isFinite(value) && value >= 0) &&
    Math.abs(profile.reduce((sum, value) => sum + value, 0) - 1) <= 0.001;
}

function distance(reference: number[], sample: number[]): number {
  return reference.reduce((sum, value, i) => sum + Math.abs(value - sample[i]), 0) / 2;
}

function spectrum(audio: Float32Array, offset: number, rate: number) {
  const re = new Float64Array(N);
  const im = new Float64Array(N);
  // FFT radix 2 con ventana de Hann y entrada en orden de bits invertido.
  for (let i = 0, j = 0; i < N; i++) {
    re[j] = audio[offset + i] * (0.5 - 0.5 * Math.cos(2 * Math.PI * i / (N - 1)));
    let bit = N >> 1;
    while (j & bit) { j ^= bit; bit >>= 1; }
    j ^= bit;
  }
  for (let length = 2; length <= N; length *= 2) {
    const half = length / 2;
    for (let k = 0; k < half; k++) {
      const angle = -2 * Math.PI * k / length;
      const c = Math.cos(angle), s = Math.sin(angle);
      for (let i = k; i < N; i += length) {
        const j = i + half;
        const real = c * re[j] - s * im[j];
        const imag = s * re[j] + c * im[j];
        re[j] = re[i] - real;
        im[j] = im[i] - imag;
        re[i] += real;
        im[i] += imag;
      }
    }
  }
  const bands = edges.slice(1).map(() => 0);
  for (let k = 1; k < N / 2; k++) {
    const hz = k * rate / N;
    const b = edges.findIndex(edge => hz < edge) - 1;
    if (b >= 0) bands[b] += re[k] ** 2 + im[k] ** 2;
  }
  const sum = bands.reduce((a,b) => a + b, 0);
  return sum > 1e-6 ? bands.map(v => v / sum) : null;
}

export function fingerprint(audio: Float32Array, rate: number): number[] {
  if (!Number.isFinite(rate) || rate < 16000 || audio.length < rate) throw new TapInconclusiveError("captura demasiado corta o frecuencia no válida");
  const frame = Math.round(rate * 0.01);
  const levels: number[] = [];
  for (let i = 0; i + frame <= audio.length; i += frame) {
    let sum = 0;
    for (let j = i; j < i + frame; j++) {
      if (!Number.isFinite(audio[j])) throw new TapInconclusiveError("muestras no válidas");
      if (Math.abs(audio[j]) >= 0.999) throw new TapInconclusiveError("micrófono saturado; reduce la intensidad del golpe");
      sum += audio[j] ** 2;
    }
    levels.push(Math.sqrt(sum / frame));
  }
  const sorted = [...levels].sort((a,b) => a-b);
  const gate = Math.max(0.009, sorted[Math.floor(sorted.length / 2)] * 4, sorted[sorted.length - 1] * 0.15);
  const profiles: number[][] = [];
  const hits: number[] = [];
  const quiet = levels.map(() => true);
  for (let i = 1; i < levels.length; i++) {
    if (levels[i] < gate || levels[i - 1] >= gate) continue;
    const start = Math.max(0, Math.floor(i * frame - N / 3));
    if (start + N > audio.length) break;
    const profile = spectrum(audio, start, rate);
    if (!profile) throw new TapInconclusiveError("golpe sin energía espectral útil");
    profiles.push(profile);
    const end = Math.min(levels.length, i + 25);
    hits.push(Math.max(...levels.slice(i, end)));
    for (let j = Math.max(0, i - 3); j < end; j++) quiet[j] = false;
    i += 24;
  }
  if (profiles.length !== 3) throw new TapInconclusiveError("se necesitan tres golpes separados y un entorno silencioso");
  const quietLevels = levels.filter((_, i) => quiet[i]).sort((a,b) => a-b);
  if (quietLevels.length < 20) throw new TapInconclusiveError("faltan intervalos sin golpes para medir el ruido");
  // Percentil alto de los segmentos sin golpes, para no ocultar conversaciones o ruido de obra.
  const noiseFloor = Math.max(1e-6, quietLevels[Math.floor((quietLevels.length - 1) * 0.9)]);
  if (hits.some(peak => 20 * Math.log10(peak / noiseFloor) < MIN_SNR_DB)) {
    throw new TapInconclusiveError("un golpe no se distingue suficientemente del ruido ambiente");
  }
  const mean = profiles[0].map((_, i) => profiles.reduce((a,p) => a + p[i], 0) / 3);
  if (profiles.some(p => distance(mean, p) > DISTANCE_LIMIT)) throw new TapInconclusiveError("los golpes tienen perfiles muy distintos");
  return mean;
}

export function compare(reference: number[], sample: number[]): "SIMILAR" | "DIFFERENT" {
  // Distancia de variación total. Umbral piloto pendiente de calibración física.
  if (!validProfile(reference) || !validProfile(sample) || reference.length !== sample.length) {
    throw new TapInconclusiveError("perfil de referencia o captura inválido; vuelve a calibrar");
  }
  const d = distance(reference, sample);
  if (Math.abs(d - DISTANCE_LIMIT) <= AMBIGUOUS_MARGIN) {
    throw new TapInconclusiveError("distancia cercana al límite experimental");
  }
  return d <= DISTANCE_LIMIT ? "SIMILAR" : "DIFFERENT";
}
