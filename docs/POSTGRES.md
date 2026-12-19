# Cambiar el almacenamiento de Águila a PostgreSQL

El backend acepta `AGUILA_DB_ENGINE=sqlite` (predeterminado) o `postgres`. Mantiene la API, la cola del teléfono en IndexedDB y la bandeja de notificaciones del servidor. Los archivos de evidencia siguen en disco. La base guarda sus rutas. No hay replicación entre motores.

## Preparación

1. Instala `python -m pip install -r requirements-core.txt`. Usa una base de datos vacía y exclusiva por obra y otra para la demo. El primer arranque registra el ámbito de forma persistente. Cambiar de obra o de modo con la misma base da error.
2. Aplica una vez `supabase/migrations/20261219133000_aguila_storage.sql` con el propietario de migraciones. En Supabase usa la secuencia de migraciones del proyecto. En PostgreSQL local puedes usar `psql -v ON_ERROR_STOP=1 -f supabase/migrations/20261219133000_aguila_storage.sql` con la conexión de destino configurada en el entorno. El catálogo de normativa usa sus propias migraciones y conexión de lectura.
3. Mantén el esquema privado `aguila` fuera de la API de datos de Supabase. No des permisos a los roles de navegador. Para un rol de backend dedicado, reemplaza `aguila_api` por el rol de esa obra y ejecuta como propietario lo siguiente.

```sql
GRANT USAGE ON SCHEMA aguila TO aguila_api;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA aguila TO aguila_api;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA aguila TO aguila_api;
REVOKE DELETE, UPDATE ON aguila.deployment FROM aguila_api;
GRANT UPDATE (singleton) ON aguila.deployment TO aguila_api;
```

El permiso de actualización de la columna fija permite bloquear la fila durante las escrituras. El backend comprueba el ámbito al abrir cada transacción. Se serializan las escrituras por obra para conservar el versionado y los reintentos. Los lectores no toman ese bloqueo. Antes de escalar conviene medir la latencia con varios inspectores y el coste de abrir conexiones.

## Arranque y copia

Configura en el entorno del proceso del backend `AGUILA_DB_ENGINE=postgres`, `AGUILA_DATABASE_URL` con la conexión de la obra, `AGUILA_SITE_ID` y `AGUILA_ENV`. Usa la conexión segura del proveedor para entornos remotos. No incluyas secretos en Git, argumentos de consola o el frontend. El script local no importa automáticamente el archivo .env.

- **Demo nueva.** Usa `AGUILA_ENV=development` solo en localhost. Al iniciar la API se cargan los datos sintéticos del proyecto. No uses ese modo sobre una base de obra.
- **Copia desde SQLite.** Antes de iniciar la API, detén las escrituras y respalda la base y las evidencias. Conserva la configuración de origen de obra, entorno y `AGUILA_DB_PATH`. Ejecuta `python -m scripts.migrate_sqlite` desde la raíz con permisos de propietario de migración. La utilidad abre SQLite en modo lectura, comprueba referencias y copia las 13 tablas de operación en una transacción PostgreSQL. Aborta si el destino contiene datos, si hay auditorías de drones o si los conteos difieren. Conserva las rutas de archivos y la secuencia de notificaciones. No mueve fotos ni audios. Si cambia el servidor, replica el directorio de evidencias por separado antes de iniciar.
- **Verificación.** Arranca `python -m uvicorn aguila.backend.app:create_app --factory --host 127.0.0.1` y comprueba sesiones, evidencias, informes y desempeño. Un error de conexión detiene el inicio. No se cambia de motor automáticamente.
- **Volver a SQLite.** Antes de aceptar escrituras nuevas basta detener la API, restaurar `AGUILA_DB_ENGINE=sqlite` y reiniciarla con la base original. Después de nuevas escrituras en PostgreSQL, concilia primero los registros para no perder cambios.

## Pruebas

Ejecuta `python -m pytest -q` sin `AGUILA_TEST_POSTGRES_DSN` para la ruta SQLite. Para repetir la suite sobre PostgreSQL configura esa variable con un DSN de pruebas en 127.0.0.1 y un rol local con CREATEDB. Las pruebas crean y eliminan únicamente bases efímeras con nombres aleatorios, aplican todas las migraciones y verifican también normativa. La prueba de copia usa una fuente SQLite sintética. No uses credenciales ni datos de producción.
