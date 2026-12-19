# Arquitectura y stack tecnológico — Águila 2.0 (MVP Hack 2026)

> Versión: 19-12-2026 · Reemplaza la arquitectura anterior de CCTV + drones (Agente Preventivo de Obra).  
> Alcance del MVP: terminaciones, un baño, un flujo completo (ver `docs/FUNDAMENTACION_PROBLEMA.md`).

## 1. Decisiones abiertas

| # | Tema | Estado | Qué falta |
|---|------|--------|-----------|
| D1 | **Modelo del agente** | ⏳ **Pendiente** | El equipo decide en la marcha: un integrante tiene acceso a modelos gratuitos. El código del agente se escribe contra una interfaz para poder cambiar de proveedor sin tocar el resto. |
| D2 | **Transcripción de voz** | 🟡 **Provisional: Whisper** | Se usa Whisper hasta que alguien del equipo indique otra API. |
| D3 | **Visión YOLO / Edge** | ✅ **Fuera del MVP** | Tras el pivote a celular + terminaciones no hay CCTV ni drones en la demo. YOLO queda en el roadmap de Fase 2 (drones DAN 151). |

## 2. Stack

| Componente | Tecnología | Motivo | Estado |
|---|---|---|---|
| Frontend | React + Vite (PWA mobile-first) | Desarrollo rápido y buena presentación; corre en el celular del inspector | Por construir |
| Estilos | Tailwind CSS | Interfaz profesional en poco tiempo | Por construir |
| Backend | Python + FastAPI | Integración con agentes y validación de datos (Pydantic) | Existe (`aguila/backend/`) |
| Agente | OpenAI Agents SDK *(propuesto)* — modelo **pendiente (D1)** | Herramientas, contexto y orquestación | Por decidir |
| Base de datos | Supabase (Postgres + Auth + Storage) | Persistencia, autenticación y actualizaciones en tiempo real | Migrar desde SQLite |
| Transcripción | Whisper *(provisional, D2)* | Reportes por voz sin escribir formularios | Por integrar |
| Notificaciones | Supabase Realtime | Evita integrar WhatsApp (y Telegram) durante el MVP | Reemplaza outbox Telegram + `/ws/live` |
| Percepción en el celular | Web Speech API (guía por voz), Laplaciano (nitidez), FFT (golpe en cerámica) | Funciona offline y sin hardware extra | Lógica existe en `aguila/domain/` |

## 3. Cómo encaja con el código actual

```text
Celular (PWA React + Tailwind)
  ├─ Guía por voz (Web Speech API, on-device)
  ├─ Foto con control de nitidez/brillo · audio de golpe 3 s · nota de voz
  └─ Cola offline → sincroniza al recuperar señal
          │
          ▼
Backend FastAPI (aguila/backend)
  ├─ Dominio existente: protocolos CChC, contratos YAML, FFT, evidencia, scoring
  ├─ Transcripción (Whisper)  → texto del hallazgo
  ├─ Agente (SDK + modelo D1) → clasifica hallazgo, asigna responsable/cláusula, verifica cierre
  └─ Escribe en Supabase
          │
          ▼
Supabase
  ├─ Postgres: unidades, inspecciones, observaciones, scorecard
  ├─ Storage: fotos antes/después (< 150 KB)
  ├─ Auth: inspector · administrador · subcontratista
  └─ Realtime → dashboard y aviso al subcontratista
```

| Pieza actual | Cambio |
|---|---|
| `storage.py` (SQLite WAL) | Pasa a Supabase Postgres. Mantener la interfaz `AguilaV2Storage` y cambiar solo la implementación. |
| `EvidenceVault` (disco local) | Fotos a Supabase Storage; se mantiene la compresión `< 150 KB`. |
| `notifier.py` (Telegram simulado + outbox TTL) | Se reemplaza por inserts que Supabase Realtime propaga. El outbox local se puede retirar o dejar solo para la cola offline. |
| `WS /ws/live` | Lo cubre Supabase Realtime; el frontend se suscribe directo a las tablas. |
| `analyzer.py` (`VlmAnalyzer`, modo determinista) | El agente implementa esta interfaz. `DeterministicOfflineAnalyzer` queda como respaldo para la demo si el modelo falla. |
| `acoustic.py`, `evidence.py`, `scoring.py`, `loaders.py` | Sin cambios. |

## 4. Notas por decisión

**D1 — Agente.** OpenAI Agents SDK no obliga a usar modelos de OpenAI: acepta cualquier endpoint compatible con Chat Completions y otros proveedores vía LiteLLM. Si los modelos gratuitos del equipo exponen un endpoint compatible, el SDK sirve igual. Mientras se decide, el backend sigue con `VLM_DRY_RUN=true`.

**D2 — Whisper.** Dos formas de usarlo:
- API de OpenAI (`whisper-1` o los modelos `gpt-4o-*-transcribe`): pago por minuto, requiere clave de OpenAI.
- Whisper open source en el backend (p. ej. `faster-whisper`): gratis, pero usa CPU/GPU del servidor.

La transcripción ocurre al sincronizar: el celular graba la nota de voz offline y el backend la transcribe cuando llega.

**D3 — YOLO.** El documento de arquitectura anterior (ultralytics + supervision, AGPL-3.0) aplica solo a la Fase 2 con drones. No se incluye en el MVP.

## 5. Variables de entorno nuevas (propuesta)

```text
SUPABASE_URL=
SUPABASE_ANON_KEY=          # frontend
SUPABASE_SERVICE_ROLE_KEY=  # solo backend, nunca en el frontend
AGENT_PROVIDER=             # pendiente (D1)
AGENT_MODEL=
AGENT_API_KEY=
TRANSCRIPTION_PROVIDER=whisper   # provisional (D2)
TRANSCRIPTION_API_KEY=
```
