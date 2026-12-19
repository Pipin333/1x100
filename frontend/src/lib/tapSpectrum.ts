// Perfil experimental de impactos. La distancia espectral no certifica adherencia.
const N = 2048;
const edges = [150, 300, 600, 1000, 1500, 2200, 3200, 4400, 6000, 8000, 11000, 15000, 19000];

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

export function fingerprint(audio: Float32Array, rate: number): number[] | null {
  if (!Number.isFinite(rate) || rate < 16000 || audio.length < rate) return null;
  const frame = Math.round(rate * 0.01);
  const levels: number[] = [];
  for (let i = 0; i + frame <= audio.length; i += frame) {
    let sum = 0;
    for (let j = i; j < i + frame; j++) {
      if (!Number.isFinite(audio[j]) || Math.abs(audio[j]) >= 0.999) return null;
      sum += audio[j] ** 2;
    }
    levels.push(Math.sqrt(sum / frame));
  }
  const sorted = [...levels].sort((a,b) => a-b);
  const gate = Math.max(0.009, sorted[Math.floor(sorted.length / 2)] * 4, sorted[sorted.length - 1] * 0.15);
  const profiles: number[][] = [];
  for (let i = 1; i < levels.length; i++) {
    if (levels[i] < gate || levels[i - 1] >= gate) continue;
    const start = Math.max(0, Math.floor(i * frame - N / 3));
    if (start + N > audio.length) break;
    const profile = spectrum(audio, start, rate);
    if (!profile) return null;
    profiles.push(profile);
    i += 24;
  }
  if (profiles.length !== 3) return null;
  const mean = profiles[0].map((_, i) => profiles.reduce((a,p) => a + p[i], 0) / 3);
  if (profiles.some(p => compare(mean, p) === "DIFFERENT")) return null;
  return mean;
}

export function compare(reference: number[], sample: number[]) {
  // Distancia de variación total. Umbral piloto pendiente de calibración física.
  const distance = reference.reduce((d, v, i) => d + Math.abs(v - sample[i]), 0) / 2;
  return distance <= 0.25 ? "SIMILAR" : "DIFFERENT";
}
