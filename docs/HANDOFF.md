# Handoff de Equipo — Águila (`hack-cchc-2026/1x100`)

**[Águila · Material vigente del equipo](entrega/README.md)** · Presentación, manual, demo y finanzas. Consultar antes de actualizar el pitch o preparar la entrega.

> **Última actualización:** sábado 19-dic-2026, 14:35 CLT *(Felipe tomando siesta — equipo puede retomar directo desde este documento)*  
> **Entrega final:** domingo 20-dic, 09:00 CLT *(congelar rama y pruebas a las 08:30)*  
> **Repo oficial:** https://github.com/hack-cchc-2026/1x100 · **Rama base:** `main`  
> **URL pública 24/7 (Cloudflare + OCI ARM64):** **https://aguila.feliperiquel.me**  
> **Plan Maestro y Negocio:** [`docs/negocio/PLAN_MAESTRO_DEFINITIVO_AGUILA.md`](./negocio/PLAN_MAESTRO_DEFINITIVO_AGUILA.md) · [`docs/negocio/Pitch_Aguila_2026.pptx`](./negocio/Pitch_Aguila_2026.pptx) *(ya incluye QR en Slide 10)*

---

## 1. Estado de `main` (verificado en verde)

- **Tests base en `main`:** `pytest -v` (**44 passed, 1 skipped** en SQLite; el skip es `test_integracion_postgres`) · Frontend `npx tsc --noEmit` OK · `node --experimental-strip-types --test` (**19 pass, 0 fail**) · `npm run build` OK.
- **Ya mergeado y activo:**
  - **PR #14 (`f1756d3`):** Agente conversacional híbrido (`gemma4:e2b` + `think: false` + `faster-whisper` CPU PyAV + 87 reglas locales + guardrails de negación/cierre/seguridad).
  - **PR #15 (`63f4fc2`):** PostgreSQL por obra + migración desde SQLite (`AGUILA_DB_ENGINE=postgres`, `docs/POSTGRES.md`). SQLite sigue siendo el default.
  - **PR #16–#17 (`127a86a`, `08a743e`):** Hardening PWA móvil (`sw.js` → `aguila-shell-v14` precargando `/app` y `/demo/Plano_demo_Aguila_A101.pdf`, íconos PNG `192`/`512`, `AccessGate` en `localStorage` + timeout `4 s`, timeout `16 s` en `/agent/turn`, `InstallPromptBanner` Android 1-toque / guía iOS).
  - **PR #18–#19 (`09dd1ed`, `0de372a`):** `Dockerfile` multi-stage (compila `frontend/dist` + copia `supabase/migrations` para las 87 reglas + `--port ${PORT:-8000}`) y `frontend/vercel.json` proxeando `/api/*` a OCI.
  - **PR #22 (`b309922`) y PR #25 (`1932b3e`):** `docs/HANDOFF.md` + paquete completo de negocio, finanzas, 4 gráficos PNG y PPTX en `docs/negocio/`.

---

## 2. Infraestructura viva (24/7 — ya NO depende del notebook de Felipe)

| Pieza | Dónde corre | URL / Acceso | Estado verificado |
| :--- | :--- | :--- | :--- |
| **App completa (Landing + PWA + API + WebSockets)** | OCI ARM64 (`aguila_api`, Docker `mem_limit: 512m`, volumen persistente `aguila_aguila_oci_data`) detrás de `microtoodles_caddy` | **https://aguila.feliperiquel.me** *(respaldo: `https://pedropenedol.duckdns.org`)* | **LIVE (`HTTP 200` en `/`, `/app`, `/sw.js v14`, PDF demo, `/health`, 87 reglas)** |
| **Inferencia IA (Ollama `gemma4:e2b` + `faster-whisper` CPU)** | PC escritorio GTX 1660 de Felipe (`C:\aguila-gpu`) | Conectado desde OCI vía `.env` (token Bearer; pedir a Felipe si hace falta) | **LIVE (`REMOTE_LLM` verificado end-to-end desde `aguila.feliperiquel.me`)** |
| **Espejo Vercel (`Pipin333/1x100`)** | Vercel + GitHub Action `.github/workflows/sync-upstream.yml` (cada 15 min) | `https://1x100-chi.vercel.app/` | Sincronizado en espejo; falta solo 1 clic *Create Deployment → `main`* en Vercel si se quiere usar como espejo secundario |

> [!CAUTION]
> **OCI es un servidor compartido** (`crafty` con 4 servers de Minecraft, `microtoodles_engine`, `microtoodles_caddy`, `jd_legacy_server`, `tooodles`). **No tocar ni detener ninguno de esos contenedores.** Si se mergean cambios nuevos a `main` y se quiere actualizar OCI, solo hacer `git pull origin main && docker compose -f docker-compose.oci.yml up -d --build` en `/home/ubuntu/aguila` (pedir llave SSH a Felipe).

---

## 3. Auditoría de los 4 PRs abiertos (orden seguro para el equipo)

Se ejecutó `git merge-tree` contra `origin/main` sobre los 4 PRs abiertos: **los 4 dan `exit=0` contra `main` hoy**, pero **#20, #21 y #23 tienen solapamientos entre sí**:

| PR | Rama | Cambio principal | Riesgo / Solapamiento | Acción recomendada |
| :---: | :--- | :--- | :--- | :--- |
| **#20** | `fix/examen-normativo-ric11` | Correcciones normativas RIC N°04/11, OGUC-A21 y tabla de fuego (+177/-20, 15 archivos) | Comparte 2 commits (`4ba3884`, `3a0ae36`) con **PR #21**, pero #20 agrega `f7c85c5` (ambigüedad OGUC-A21). | **1° en revisar y mergear.** Correr `pytest -v` antes de mergear. |
| **#21** | `claude/project-thread-2vbvqr` | Entrecruce normativo por control (`cumple`/`no cumple`/`requiere revisión`) + Baño accesible (+1534/-7, 17 archivos) | Toca `app.py`, `storage.py`, `models.py`, `ManagerWorkspace.tsx`, `styles.css`, `types.ts` (**choca con #23**). **No toca `postgres.py`** (solo SQLite). | **2° en revisar** tras mergear #20 (hacer `git merge origin/main`, correr `pytest -v` + `tsc` + `node --test` + `npm run build` y probar en celular). |
| **#23** | `claude/project-thread-df8thv` | Agente de soluciones y planificación con humano en el ciclo (+2024/-3, 16 archivos) | Toca los mismos 6 archivos core que #21 (`app.py`, `storage.py`, `models.py`, `ManagerWorkspace.tsx`, `styles.css`, `types.ts`). **No toca `postgres.py`**. | **3° en revisar** tras #21 (resolver conflictos en `app.py`/`storage.py`/`ManagerWorkspace.tsx`, correr suite completa + `npm run build`). Evaluar si conviene meterlo hoy o dejarlo post-demo si compromete estabilidad. |
| **#24** | `docs/handoff-2026-12-19` | Agrega `docs/HANDOFF_RAMAS_PRS_2026-12-19.md` (+140/-0) | **Duplica y queda desactualizado** frente a este `docs/HANDOFF.md` (no incluye OCI, Cloudflare `aguila.feliperiquel.me`, PR #15 mergeado ni `docs/negocio/`). | **Cerrar sin mergear** (reemplazado por `docs/HANDOFF.md`). |

---

## 4. Qué queda pendiente antes del domingo 20-dic 08:30 (ordenado por impacto)

1. **Triaje de PRs #20 → #21 → #23 y cierre de #24** (siguiendo la tabla §3). Si se mergea código nuevo, re-desplegar `aguila_api` en OCI para que `https://aguila.feliperiquel.me` refleje los cambios.
2. **Sincronizar documentación para la rúbrica CChC (`+20%` Anexo 1):**
   - Actualizar `README.md` y `docs/DOCUMENTO_CERO_AGUILA_V2.md §6` con el estado real (`aguila.feliperiquel.me`, `gemma4:e2b`, 87 reglas, 63+ tests) y copiar las **5 respuestas obligatorias del Anexo 1** desde [`docs/negocio/PLAN_MAESTRO_DEFINITIVO_AGUILA.md` §2](./negocio/PLAN_MAESTRO_DEFINITIVO_AGUILA.md).
   - Limpiar `docs/ARQUITECTURA_STACK.md` (todavía menciona Tailwind CSS, OpenAI Agents SDK y Supabase Realtime, que no se usan).
   - Verificar en la plataforma `hack2026.communityos.io` que la **Ficha de Proyecto** y la **Declaración de Trabajo Previo** incluyan explícitamente: asistentes de IA usados, modelos open-source y datos **100% sintéticos** (Ley 19.628).
3. **Ensayo físico en celular (Galaxy A56 / cualquier Android Chrome):**
   - Abrir `https://aguila.feliperiquel.me`, recargar una vez con señal (`aguila-shell-v14`), probar **Iniciar Demo → Plano PDF A101 → Hablar (voz real) → Modo Avión → reconexión → Bandeja Encargado Antes vs. Después**.
   - Grabar video de respaldo de 90 s por si falla el Wi-Fi del recinto.
4. **Pre-pitch (T-10 y T-3 min):** enviar una consulta de prueba a `/api/v1/agent/turn` para mantener caliente `gemma4:e2b` en la GTX 1660 (`keep_alive: 15m`; en frío tarda ~13 s y cae a fallback determinista).

---

## 5. Reglas del repo (`AGENTS.md` e invariantes)

- **Nunca push directo a `main`:** siempre rama `feat|fix|chore|docs/<slug>` + PR + tests en verde.
- **Conventional Commits** con encabezado `<= 72` caracteres.
- **Prohibido debilitar o borrar tests.** Correr `pytest -v` y (si tocas `frontend/`) `npx tsc --noEmit`, `node --experimental-strip-types --test` y `npm run build`.
- **Cero secretos en git.** Mantener `AGUILA_OFFLINE_MODE=true` y `*_DRY_RUN=true` por defecto.
- **Invariantes de producto:** la IA/foto nunca auto-cierran hallazgos (siempre confirmación humana del Encargado); nunca instruir presurizar cañerías (`RIDAA-R03`) ni abrir tableros energizados (`RIC-E04`/`RIC-E07`); Landing `/` y `/app` sin menciones a hackathon/equipo.
- Si cambias `frontend/public/sw.js` o assets, sube `CACHE_NAME` (hoy `aguila-shell-v14`).
