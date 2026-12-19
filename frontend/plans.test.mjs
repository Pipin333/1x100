import test from 'node:test';
import assert from 'node:assert/strict';
import { detectRooms, planInstanceId } from './src/lib/planRooms.ts';

test('classifies labels regardless of accents or case and preserves the trimmed spelling', () => {
  const cases = [
    ['  Baño  ', 'BANO_PRINCIPAL'],
    ['Baño 2', 'BANO_PRINCIPAL'],
    ['baño principal', 'BANO_PRINCIPAL'],
    ['BANO PRINCIPAL', 'BANO_PRINCIPAL'],
    ['cOcInA', 'COCINA'],
    ['Dormitorio 1', 'DORMITORIO_ESTAR'],
    ['DORMITORIO 2', 'DORMITORIO_ESTAR'],
    ['Estar', 'DORMITORIO_ESTAR'],
    ['Living comedor', 'DORMITORIO_ESTAR'],
    ['Tablero eléctrico', 'TABLERO_ELECTRICO'],
    ['TABLERO ELECTRICO', 'TABLERO_ELECTRICO'],
  ];
  assert.deepEqual(
    detectRooms(cases.map(([text]) => ({ text, page: 1 }))),
    cases.map(([text, room_code]) => ({ label: text.trim(), page: 1, room_code })),
  );
});

test('retains manual review rooms and repeated labels in encounter order', () => {
  assert.deepEqual(detectRooms([
    { text: 'Cocina', page: 2 },
    { text: '  Terraza ', page: 2 },
    { text: 'Cocina', page: 2 },
    { text: 'Logia', page: 1 },
    { text: 'Cocina', page: 1 },
  ]), [
    { label: 'Cocina', page: 2, room_code: 'COCINA' },
    { label: 'Terraza', page: 2, room_code: null },
    { label: 'Cocina', page: 2, room_code: 'COCINA' },
    { label: 'Logia', page: 1, room_code: null },
    { label: 'Cocina', page: 1, room_code: 'COCINA' },
  ]);
});

test('skips dimensions, sheet headers, prose mentioning rooms, and blanks', () => {
  const noise = ['', '   ', '3,50 x 2,40 m', '12.5 m²', 'LÁMINA 01', 'PLANTA GENERAL',
    'Verificar la instalación del tablero eléctrico antes de continuar.',
    'La cocina tiene acceso a la terraza.'];
  assert.deepEqual(detectRooms(noise.map(text => ({ text, page: 1 }))), []);
  assert.deepEqual(detectRooms([]), []);
});

test('builds stable IDs from the session, zero-based room index and step', () => {
  assert.equal(planInstanceId('ses_A', 0, 'STEP'), 'ses_A__r0__STEP');
  assert.equal(planInstanceId('ses_A', 1, 'STEP'), 'ses_A__r1__STEP');
  assert.equal(planInstanceId('ses_B', 12, 'CHECK_2'), 'ses_B__r12__CHECK_2');
  assert.equal(planInstanceId('ses_A', 0, 'STEP'), 'ses_A__r0__STEP');
});
