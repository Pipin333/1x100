---
name: control-acceso
description: Usar al trabajar en login, roles (inspector, subcontratista, administrador), permisos, políticas RLS o protección de endpoints y archivos de Águila.
---

# Control de acceso en Águila

La autenticación es Supabase Auth. La autorización se aplica en dos capas que deben decir lo mismo: políticas RLS en Postgres y dependencias de FastAPI en el backend. El frontend solo oculta botones; nunca es la única barrera.

## Roles y permisos

| Acción | Inspector | Subcontratista | Administrador |
|---|---|---|---|
| Ver protocolos y contratos | Sí | Solo su contrato | Sí |
| Crear inspecciones y hallazgos | Sí | No | No |
| Ver hallazgos | De su obra | Solo los asignados a su empresa | De su obra |
| Subir foto de reparación | No | Solo en sus hallazgos abiertos | No |
| Validar cierre (antes vs después) | Sí | No | No |
| Ver scorecard e índice de recontratación | Sí | No | Sí |
| Generar Acta de Recepción / aprobar Estado de Pago | No | No | Sí |

Si una acción nueva no está en la tabla, agregarla aquí en el mismo PR y preguntar al equipo quién debe poder hacerla.

## Modelo de datos

- Tabla `profiles` con `id uuid` → `auth.users`, `role` (`inspector`, `subcontractor`, `admin`), `project_id` y, para subcontratistas, `subcontractor_id` (el mismo de `config/subcontractor_contracts.yaml`).
- El rol se lee de `profiles` o de un claim propio en el JWT (custom access token hook). No usar `user_metadata` para decidir permisos: el propio usuario puede editarlo.

## RLS

- `alter table ... enable row level security` en cada tabla, en la misma migración que la crea.
- Una política por acción (`select`, `insert`, `update`, `delete`) y por rol; sin políticas `using (true)` salvo en datos de referencia públicos.
- Ejemplo: el subcontratista ve solo sus hallazgos.

```sql
create policy "subcontratista ve sus hallazgos"
on public.observations for select
to authenticated
using (
  subcontractor_id = (
    select p.subcontractor_id from public.profiles p where p.id = (select auth.uid())
  )
);
```

- Storage: políticas sobre `storage.objects` del bucket `evidence` con la misma lógica (el subcontratista solo escribe `after.jpg` de sus hallazgos).

## Backend (FastAPI)

- Validar el JWT de Supabase en una dependencia (`Depends`) que devuelva el usuario y su rol; cada endpoint de escritura declara el rol que exige.
- La `SUPABASE_SERVICE_ROLE_KEY` salta RLS: usarla solo para tareas del sistema (semilla, transcripción, agente) y nunca en respuestas al frontend ni en el bundle de React.
- Responder `401` sin sesión y `403` con sesión sin permiso, sin revelar si el recurso existe.
- Registrar quién valida cada cierre (`closed_by`) para la trazabilidad del Estado de Pago.

## Demo y desarrollo

- Crear tres usuarios de prueba, uno por rol, en `supabase/seed.sql`, con correos ficticios (`inspector@demo.local`, etc.). No usar correos reales del equipo.
- Mientras Supabase no esté configurado, el backend corre sin autenticación solo con `AGUILA_ENV=development`; nunca en otro entorno.

## Antes de abrir el PR

- Probar cada endpoint o tabla nueva con los tres roles y sin sesión.
- Revisar que ninguna clave de servicio quede en el frontend (`grep -r SERVICE_ROLE frontend/`).
- Para cambios grandes de acceso, correr `/security-review`.
