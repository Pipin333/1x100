# Muestra de baño para la demo

Fotos para el flujo de la demo (Fase 1: terminaciones de un baño).

| Archivo | Qué es | Uso en el flujo |
|---|---|---|
| `piso_bano_real.jpg` | Foto real del piso de porcelanato de gran formato de un baño (sede del Hack 2026). Recortada al piso, sin metadatos EXIF. | Foto "después" (cierre). |
| `antes_marcada.jpg` | La misma foto con una palmeta marcada en rojo y la etiqueta "hallazgo SIMULADO para demo". | Foto "antes" (hallazgo). |

## Qué es real y qué es simulado

- **Real:** la foto del piso y su terminación (porcelanato con juntas visibles).
- **Simulado:** el sonido hueco de la palmeta (WAV sintético), la unidad `DEPTO-402` y el historial del subcontratista (`data/fixtures/seed_inspections.json`). La foto no muestra un defecto visible: el hallazgo se detecta por el golpe, no por la imagen.
- La foto "después" es la misma foto sin marca. En la demo en vivo conviene tomar la foto de cierre en el momento.

## Correr el flujo

```bash
python scripts/demo_bano.py                               # en memoria
python scripts/demo_bano.py --url http://127.0.0.1:8000   # contra la API levantada
```

Recorre: golpe hueco → observación en `BANO_PRINCIPAL / CERAMICA_ADHERENCIA` → Cerámicas Sur, contrato CT-2026-014, Cláusula 4.2 → plazo 48 h y unidad bloqueada → cierre con foto → unidad liberada → índice de Cerámicas Sur.
