# 1X100 — Águila 2.0

Repositorio del equipo **1X100** en el **Hack 2026 CChC** (18 al 20 de diciembre de 2026).

**Track:** Agentes para la obra  
**Integrantes:** Felipe Riquelme (Líder · Contacto principal), Alexander Colque, Rodolfo Recabarren

**Águila 2.0** es un **Copiloto de Inspección de Terminaciones y Control Contractual** que opera con el único hardware presente en el 100% de las faenas: el celular del inspector. Guía pasos físicos en terreno basados en el **Manual de Tolerancias para Edificaciones CChC**, evalúa evidencia acústica y fotográfica, exige cierre verificado *antes vs después*, cruza cada hallazgo contra el **contrato activo del subcontratista** y calcula un **Índice de Recontratación con Nivel de Certeza estadística (`N`)**.

## Arquitectura en 2 Capas (Sin Servidor Central en Obra)

1. **Capa 1 — Celular del inspector (100% offline, gama media-baja):** guía por voz nativa (`Web Speech API`), control de nitidez e iluminación on-device (Laplaciano 2D), análisis acústico FFT de golpe en cerámica (3 s) y cola offline.
2. **Capa 2 — Backend + VLM Serverless asincrónico:** sincronización de fotos comprimidas (`< 150 KB`), verificación semántica VLM (actualmente en modo `VLM_DRY_RUN=true` determinista), cruce contractual, outbox con TTL anti-ráfagas, bloqueo de unidad para Estado de Pago y Acta de Recepción.

**Stack del MVP (React + Vite + Tailwind, FastAPI, Supabase, agente y Whisper provisional):** ver [`docs/ARQUITECTURA_STACK.md`](docs/ARQUITECTURA_STACK.md), con las decisiones abiertas marcadas.

## Roadmap Fase 2 — Drones Multi-Etapa (DGAC DAN 151)

- **Obra gruesa:** vuelos periódicos autorizados para control de avance diario/semanal y estados de pago.
- **Inspección exterior final:** fachadas, techumbres, sellos exteriores y terrazas en altura.
- **Instrumentación complementaria:** termografía para humedad y puentes térmicos sobre el mismo motor contractual.

## Estructura del Repositorio

```text
1x100/
├── config/
│   ├── inspection_protocols.yaml      # Protocolos guiados por recinto (Manual CChC)
│   └── subcontractor_contracts.yaml   # Contratos activos, cláusulas, SLA y % retención
├── data/
│   ├── fixtures/seed_inspections.json # Datos sintéticos iniciales (50 inspecciones)
│   └── evidence/                      # Fotos antes/después comprimidas (<150 KB, gitignored)
├── aguila/
│   ├── domain/                        # Modelos, cargadores YAML, FFT acústico, evidencia, VLM, scoring
│   └── backend/                       # FastAPI, SQLite WAL, outbox con TTL y reportes
├── docs/
│   ├── DOCUMENTO_CERO_AGUILA_V2.md    # Doc 0 + Ficha de Producto + textos Hack 2026
│   ├── ARQUITECTURA_STACK.md          # Stack del MVP y decisiones abiertas
│   ├── PROBLEMA_PITCH.md              # El problema en una página, para el pitch
│   ├── FUNDAMENTACION_PROBLEMA.md     # Problema detallado: alcance, evidencia, indicadores
│   └── fuentes/                       # Documentos de trabajo originales (.docx y .md)
├── tests/                             # Suite pytest
└── scripts/run_local.ps1              # Arranque local en Windows
```

## Requisitos y Variables de Entorno

- Python `3.12+` (`requirements-core.txt`).
- Copia `.env.example` a `.env` antes de levantar el servicio:

```powershell
Copy-Item .env.example .env
```

Los servicios externos (`TELEGRAM_DRY_RUN=true`, `VLM_DRY_RUN=true`, `AGUILA_OFFLINE_MODE=true`) permanecen desactivados por defecto hasta autorización explícita.

## Ejecución Local (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\pip.exe install -r requirements-core.txt
.\scripts\run_local.ps1
```

Salud local: `http://127.0.0.1:8000/api/v1/health`.

## 🐳 Ejecución con Docker

```bash
git clone https://github.com/hack-cchc-2026/1x100.git
cd 1x100
cp .env.example .env
docker compose up --build
```

API resultante: `http://localhost:8000/api/v1/health`.

## Pruebas Automatizadas

```powershell
.\.venv\Scripts\pytest.exe -v
```

## Endpoints Principales

- `GET /api/v1/health` · Estado y versiones de YAML.
- `GET /api/v1/protocols` · Protocolos guiados CChC por recinto.
- `GET /api/v1/contracts` · Contratos activos de subcontratistas.
- `POST /api/v1/inspections/analyze-tap` · Análisis acústico FFT (WAV PCM 16-bit).
- `POST /api/v1/observations` · Registro de observación con foto opcional y cruce contractual.
- `GET /api/v1/observations` · Listado filtrable.
- `POST /api/v1/observations/{observation_id}/close` · Verificación de cierre *antes/después*.
- `GET /api/v1/evidence/{file_id}.jpg` · Evidencia segura sin *path traversal*.
- `GET /api/v1/units` · Estado `READY_FOR_HANDOVER` vs `BLOCKED_FOR_HANDOVER`.
- `GET /api/v1/subcontractors/scorecard` · Ranking auditable de recontratación con certeza `N`.
- `POST /api/v1/reports/reception` · Acta consolidada y retenciones sugeridas.
- `WS /ws/live` · Actualizaciones en tiempo real.
