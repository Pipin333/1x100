# AGENTS.md — Guía para personas y agentes de IA

**[Águila · Material vigente del equipo](docs/entrega/README.md)** · Presentación, manual, demo y finanzas. Consultar antes de actualizar el pitch o preparar la entrega.

Este archivo aplica a todo el equipo 1X100 y a cualquier agente (Claude, Codex, Copilot, etc.) que trabaje en este repositorio.

## Regla de ramas (obligatoria)

**Nadie trabaja ni hace push directo a `main`. Todo cambio va en una rama y entra por Pull Request.**

1. Parte siempre desde `main` actualizado:
   ```bash
   git checkout main && git pull
   git checkout -b <tipo>/<descripcion-corta>
   ```
2. Nombra la rama con un prefijo según el tipo de cambio:
   - `feat/` funcionalidad nueva (ej. `feat/captura-foto-offline`)
   - `fix/` corrección (ej. `fix/scoring-certeza`)
   - `docs/` documentación (ej. `docs/pitch-final`)
   - `chore/` configuración, dependencias, CI
   - Los agentes de Claude usan `claude/...`, que es válido.
3. Commits pequeños y con mensaje claro (`feat: ...`, `fix: ...`, `docs: ...`).
4. Abre un Pull Request hacia `main` y pide revisión a otro integrante antes de hacer merge.
5. Si `main` avanzó, trae los cambios con `git pull origin main` (merge) en tu rama. No reescribas historia de ramas ajenas ni uses `push --force` sobre ramas compartidas.
6. Borra la rama después del merge.

Los agentes de IA deben seguir la misma regla: crear su propia rama, nunca hacer push a `main` y entregar el trabajo como Pull Request.

## Contexto del proyecto

- Producto: **Águila 2.0**, copiloto de inspección de terminaciones y control contractual (Hack 2026 CChC, track Agentes para la obra). Ver `README.md`.
- Stack del MVP y decisiones abiertas: `docs/ARQUITECTURA_STACK.md`. No fijes proveedor de modelo para el agente sin consultarlo con el equipo.
- Código Python en `aguila/` (dominio y backend FastAPI). Configuración en `config/`, datos sintéticos en `data/fixtures/`.

## Antes de abrir un PR

- Ejecuta las pruebas: `python -m pytest`.
- No subas secretos: usa `.env` (está en `.gitignore`) y documenta variables nuevas en `.env.example`.
- Mantén los servicios externos en modo `*_DRY_RUN=true` por defecto.

## Skills del repositorio

En `.claude/skills/` hay skills que Claude Code carga solas cuando la tarea las necesita (otros agentes pueden leerlas como guía):

- `ux-inspeccion-movil`: diseño y revisión de pantallas de la PWA en terreno, con accesibilidad.
- `base-datos-supabase`: esquema, migraciones, Storage y Realtime en Supabase, y migración desde SQLite.
- `control-acceso`: roles, RLS, Supabase Auth y protección de endpoints.
