import test from 'node:test'
import assert from 'node:assert/strict'
import { fingerprint, compare } from './src/lib/tapSpectrum.ts'

function taps(rate, hz, gain = 0.6, count = 3) {
  const audio = new Float32Array(3 * rate)
  for (let hit = 0; hit < count; hit++) {
    const offset = Math.round((0.5 + hit) * rate)
    for (let i = 0; i < rate / 2; i++) {
      const t = i / rate
      const value = gain * Math.exp(-14 * t) * Math.sin(2 * Math.PI * hz * t)
      audio[offset + i] = Math.max(-1, Math.min(1, value))
    }
  }
  return audio
}

function profile(rate, hz, gain) {
  const result = fingerprint(taps(rate, hz, gain), rate)
  assert.ok(Array.isArray(result) && result.length > 1)
  assert.ok(result.every(x => Number.isFinite(x) && x >= 0 && x <= 1.000001))
  assert.ok(result.some(x => x > 0))
  return result
}

for (const rate of [44100, 48000]) {
  test(rate + ' Hz compares three impacts independently of gain', () => {
    assert.equal(compare(profile(rate, 500, 0.7), profile(rate, 500, 0.25)), 'SIMILAR')
  })

  test(rate + ' Hz distinguishes low and high impacts', () => {
    assert.equal(compare(profile(rate, 500), profile(rate, 4500)), 'DIFFERENT')
  })

  const invalid = {
    silence: () => new Float32Array(3 * rate),
    clipping: () => taps(rate, 500, 4),
    'single impact': () => taps(rate, 500, 0.6, 1),
    'continuous tone': () => new Float32Array(3 * rate).map(
      (_, i) => 0.5 * Math.sin(2 * Math.PI * 500 * i / rate)
    ),
  }
  for (const [name, capture] of Object.entries(invalid)) {
    test(rate + ' Hz rejects ' + name, () => {
      assert.equal(fingerprint(capture(), rate), null)
    })
  }
}
