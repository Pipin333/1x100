# 1X100 — Águila 2.0

Repositorio del equipo **1X100** en el **Hack 2026 CChC** (18 al 20 de diciembre de 2026).

**Track:** Agentes para la obra  
**Integrantes:** Felipe Riquelme (Líder · Contacto principal), Alexander Colque, Rodolfo Recabarren

**Águila 2.0** es la **capa inteligente de terreno *offline-first* que alimenta a iConstruye / ERP** (no reemplaza a iConstruye, Calidad Cloud ni Foco en Obra). Opera con el único hardware presente en el 100% de las faenas: el celular del inspector. Guía pasos físicos en terreno basados en el **Manual de Tolerancias CDT/CChC (3ª ed., mayo 2018 — Doc. Nº 42)**, evalúa evidencia acústica y fotográfica, exige cierre verificado *antes vs después*, cruza cada hallazgo contra la cláusula exacta del **contrato activo del subcontratista** (retención técnica 5%–10% sobre flujo líquido, separada de la retención laboral F30-1 Ley 20.123 y criterio IVA SII) y calcula un **Índice de Recontratación con Nivel de Certeza estadística (`N`)** para respaldar licitaciones y el derecho a repetir (Art. 18 LGUC).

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

## Endpoints Principales (Revisión 3 — P0 + P1)

- `GET /api/v1/health` · Estado, versiones de YAML y `notified_channel_default` (`Bandeja_Encargado_Obra`).
- `GET /api/v1/protocols` · Protocolos guiados CDT/CChC por recinto (con `order` y `required_evidence`).
- `GET /api/v1/sites/{site_id}/assignment` · `PUT` / `DELETE` · Encargado de obra asignado (si falta: `"Falta asignar encargado"`).
- `POST /api/v1/sessions` · `GET /api/v1/sessions` · `GET /api/v1/sessions/{session_id}` · Sesiones con alcance congelado (`A=C+O+P`).
- `POST /api/v1/sessions/{session_id}/pause` · `resume` · Pausa y reanudación preservando estado confirmado.
- `POST /api/v1/sessions/{session_id}/controls/{instance_id}/evaluate` · Evaluación idempotente (`op_id` + `SHA-256`, `409 Conflict` ante discrepancia), validación de evidencia y hallazgos sin perder audio previo.
- `POST /api/v1/sessions/{session_id}/reports` · Informe versionado (`v1 PARCIAL`, `v2 COMPLETO`) dirigido al encargado de obra.
- `GET /api/v1/manager/inbox` · Bandeja del encargado (informes y hallazgos `PENDING_REVIEW`).
- `POST /api/v1/observations/{observation_id}/close` · Adjunta foto posterior (**NO cierra automáticamente**).
- `POST /api/v1/observations/{observation_id}/review` · Decisión humana autorizada (`QUALITY_LEAD` / `SITE_MANAGER`).
- `GET /api/v1/contracts` · Contratos P1 (sin exponer montos al rol `INSPECTOR`).
- `POST /api/v1/inspections/analyze-tap` · Análisis acústico FFT (WAV PCM 16-bit con detección de saturación/clipping).
- `GET /api/v1/evidence/{file_id}.{ext}` · Evidencia segura JPEG (`<150 KB`, sin EXIF) o WAV sin *path traversal*.
- `GET /api/v1/units` · `GET /api/v1/subcontractors/scorecard` · `POST /api/v1/reports/reception` · Módulos complementarios conservados fuera del recorrido P0.
- `WS /ws/live` · Actualizaciones en tiempo real.

## PWA Mobile-First en Samsung Galaxy A56 (Android Chrome)

El backend sirve automáticamente la PWA compilada desde `frontend/dist/` en el puerto `8000`:

```powershell
# 1. Compilar la PWA
cd C:\Users\Mike\Documents\1x100\frontend
npm install
npm run build

# 2. Levantar API + PWA en un solo proceso
cd C:\Users\Mike\Documents\1x100
.\scripts\run_local.ps1
```

**Para habilitar micrófono (`getUserMedia`), Service Worker e IndexedDB en el Galaxy A56:**
Chrome en Android exige contexto seguro (`https://` o `http://localhost`):
1. **Opción recomendada (cable USB, cero red externa):** con depuración USB activa en el A56, ejecuta:
   ```powershell
   adb reverse tcp:8000 tcp:8000
   ```
   y abre `http://localhost:8000` en Chrome del A56.
2. **Opción inalámbrica (misma Wi-Fi / demo en sala):** exponer el puerto `8000` mediante un túnel HTTPS (ej. Cloudflare Tunnel / ngrok) y abrir esa URL HTTPS en el A56.

**Estado real verificado vs. pendiente físico:**
- **Verificado en este equipo:** `12/12` pruebas Python (`pytest -v`) cubriendo caso referencia `30/23/4/3 → 90,0%/85,2%` y `100%/76,7%`, visita sin hallazgos, `E=0`, `NA`, 2 hallazgos en 1 control, foto borrosa, pausa/reanuda, idempotencia `200`/`409`, encargado ausente, contrato ausente, RBAC de cierre humano, clipping FFT y hash SHA-256 + compilación `vite build` (`dist/` generado en `1.12s`).
- **Pendiente de verificación física:** prueba end-to-end en el **Samsung Galaxy A56** (permisos de cámara/micrófono denegados, modo avión + reinicio de Chrome, reconexión y prueba real sobre 2 cerámicas).
