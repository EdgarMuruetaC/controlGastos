# Esquema de base de datos y ambientes

Guía para crear las tablas del proyecto en una base de datos nueva y para
apuntar la API a distintos ambientes sin tocar código fuente.

## Cómo funciona

- El esquema vive como **scripts SQL planos** en `backend/sql/`, versionados en
  el repositorio. No se crea con `create_all` ni con herramientas que escriban
  estado en la base.
- Los scripts son **idempotentes** (`CREATE TABLE IF NOT EXISTS`): se pueden
  ejecutar varias veces sin error.
- **Solo crean las tablas propias del proyecto.** Nunca eliminan, alteran ni
  tocan tablas ajenas a controlGastos.
- El ambiente activo se elige con la variable `APP_ENV` (por defecto `local`).
- `backend/app/config.py` carga el archivo `backend/.env.<APP_ENV>` al arrancar.
  Las variables ya presentes en el sistema **siempre ganan** sobre el archivo.
- La cadena de conexión sale de `DATABASE_URL`.

## Preparar un ambiente

1. Copiar la plantilla correspondiente desde `backend/envs/` a `backend/` con el
   nombre del ambiente:

   ```bash
   cp backend/envs/local.env.example backend/.env.local
   cp backend/envs/remoto.env.example backend/.env.produccion
   ```

2. Editar el archivo copiado con las credenciales reales del ambiente.

Los archivos `.env.<ambiente>` reales **no se versionan** (ver `.gitignore`).
Solo se versionan las plantillas de `backend/envs/`.

## Crear las tablas en una base de datos nueva

Un solo comando aplica todos los scripts en orden:

```bash
cd backend
APP_ENV=produccion python -m app.aplicar_sql
```

Esto crea las tablas `categorias`, `subcategorias` y `cuentas_tarjetas` con sus
columnas, claves foráneas e índices.

Alternativa con `psql` directo, sin Python:

```bash
psql "postgresql://usuario:password@host:5432/basedatos" -f backend/sql/001_esquema_inicial.sql
```

## Apuntar a otro ambiente

Cambiar solo `APP_ENV` (o exportar `DATABASE_URL` directamente):

```bash
APP_ENV=produccion uvicorn app.main:app --host 0.0.0.0 --port 8000
```

No se modifica ningún archivo de código.

## Bases con encoding SQL_ASCII

Algunos servidores PostgreSQL tienen la base creada con `SQL_ASCII` en vez de
`UTF8` (común en instalaciones antiguas o migradas). En ese caso psycopg no
decodifica los textos y los devuelve como `bytes`, lo que rompe SQLAlchemy con:

```
TypeError: cannot use a string pattern on a bytes-like object
```

La solución es forzar el encoding del cliente en la URL de conexión, sin tocar
código:

```
DATABASE_URL=postgresql+psycopg://usuario:password@host:5432/basedatos?client_encoding=utf8
```

Para saber si una base tiene este problema:

```sql
SHOW server_encoding;   -- SQL_ASCII  -> agregar ?client_encoding=utf8
```

## Agregar un cambio de esquema

1. Crear un nuevo archivo numerado en `backend/sql/`, por ejemplo
   `002_agregar_columna_x.sql`.
2. Escribirlo de forma idempotente (`IF NOT EXISTS`, `ADD COLUMN IF NOT EXISTS`).
3. Aplicarlo con `python -m app.aplicar_sql`.

Los scripts se ejecutan en orden alfabético, por eso el prefijo numérico.

## Tests

```bash
cd backend
python -m pytest -q
```
