---
name: base-datos-supabase
description: Usar al crear o cambiar tablas, migraciones, consultas, Storage o Realtime de Supabase en Águila, o al migrar el almacenamiento SQLite actual.
---

# Base de datos de Águila (Supabase)

El MVP usa Supabase: Postgres, Storage, Auth y Realtime (`docs/ARQUITECTURA_STACK.md`). Hoy el backend persiste en SQLite (`aguila/backend/storage.py`, clase `AguilaV2Storage`). La migración cambia la implementación, no la interfaz: los endpoints de `aguila/backend/app.py` no deberían enterarse.

## Reglas

1. **Todo cambio de esquema es una migración versionada** en `supabase/migrations/<timestamp>_<descripcion>.sql`, creada con `supabase migration new <descripcion>`. Nunca cambiar el esquema a mano en el panel de un proyecto compartido.
2. **Probar primero en local** (`supabase start`, `supabase db reset`) y después aplicar en el proyecto remoto. Un cambio en el proyecto remoto que borre datos (`DROP`, `TRUNCATE`, `DELETE` masivo) necesita el visto bueno del equipo.
3. **RLS activado en todas las tablas** del esquema `public` desde la misma migración que las crea. Las políticas siguen la skill `control-acceso`.
4. **Datos sintéticos solamente.** La semilla sale de `data/fixtures/seed_inspections.json` y va en `supabase/seed.sql`. No subir datos reales de obras ni de personas.
5. **Secretos:** `SUPABASE_SERVICE_ROLE_KEY` solo en el backend y en `.env`. Documentar variables nuevas en `.env.example`.
6. **Modo seco por defecto:** mientras no haya proyecto Supabase configurado, el backend sigue con SQLite. Elegir la implementación con una variable (p. ej. `AGUILA_STORAGE=sqlite|supabase`), con `sqlite` por defecto.

## Esquema de referencia (desde SQLite)

| Tabla SQLite | Tabla Postgres | Cambios |
|---|---|---|
| `units` | `units` | `updated_at timestamptz`; `handover_status` como enum o `check`. |
| `unit_inspections` | `unit_inspections` | FK a `units`; `inspected_at timestamptz`; `inspector_id uuid` → `auth.users`. |
| `observations` | `observations` | FK a `units`; `severity` y `status` con `check`; `payload_json` → `payload jsonb`; columnas `photo_before_path` y `photo_after_path` hacia Storage. |
| `notification_outbox` | se retira | Lo reemplaza Realtime sobre `observations`. Mantener solo si se necesita la cola offline en el servidor. |
| `drone_roadmap_audits` | no migrar | Fase 2, fuera del MVP. |

Mantener los mismos valores de estado que el dominio (`ObservationStatus`, `DeliveryStatus` en `aguila/domain/models.py`), por ejemplo `VERIFIED_CLOSED`, para que el scoring no cambie.

La regla de bloqueo de unidad (`_recompute_unit_status`: una observación `CRITICAL` abierta bloquea la entrega) debe vivir en un solo lugar. Si pasa a Postgres como trigger, quitarla del código Python en el mismo PR.

## Storage

- Bucket privado `evidence` con rutas `<unit_id>/<observation_id>/before.jpg` y `.../after.jpg`.
- Mantener la compresión `< 150 KB` antes de subir (`aguila/domain/evidence.py`).
- Servir con URLs firmadas de vida corta, nunca con bucket público.

## Realtime

- Publicar solo las tablas que el frontend necesita escuchar (`observations`, `units`).
- Realtime respeta RLS: cada rol recibe solo las filas que puede leer.

## Antes de abrir el PR

- `supabase db reset` aplica todas las migraciones y la semilla sin errores.
- `python -m pytest` pasa con `AGUILA_STORAGE=sqlite`.
- Ninguna tabla nueva queda sin RLS (revisar con los advisors de Supabase si hay proyecto conectado).
- Para guía general de Postgres y Supabase, el equipo puede instalar `npx skills add supabase/agent-skills`.
