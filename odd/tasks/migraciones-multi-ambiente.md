# Feature: Migraciones versionadas y multi-ambiente

Base de datos con esquema versionado en el repo y selección de ambiente por configuración.

## Specs

- **S1**: El esquema de la base de datos debe estar versionado en el repositorio como scripts SQL aplicables, no creado implícitamente por `create_all`.
- **S2**: Debe existir una carpeta dentro del repo que contenga todos los scripts necesarios para crear el esquema completo en una base de datos vacía.
- **S3**: Apuntar a otro ambiente debe requerir únicamente cambiar configuración, sin modificar código fuente.
- **S4**: Debe ser posible instalar todos los componentes del esquema en una base de datos nueva de otro ambiente con un solo comando.
- **S5**: Los archivos con credenciales reales no deben versionarse; debe existir una plantilla versionada sin secretos.
- **S6**: La migración inicial debe reproducir exactamente el esquema actual: tablas `categorias`, `subcategorias`, `cuentas_tarjetas` con sus columnas, tipos, nulabilidad, defaults, claves foráneas e índices.
- **S7**: El comportamiento existente de la API no debe cambiar: los 3 tests de backend deben seguir pasando.
- **S8**: Los scripts NO deben usar Alembic ni ninguna herramienta que escriba estado de migración en la base. La base destino está en uso por otros sistemas: los scripts solo pueden crear tablas propias (prefijo `cg_`) y nunca eliminar, alterar ni tocar tablas ajenas.

## Tasks

- **T1** (S1, S2, S6, S8): Scripts SQL versionados en `backend/sql/` con el esquema actual (prefijo `cg_`, idempotentes) — **hecho**
- **T2** (S3, S4, S5): Soporte multi-ambiente con `APP_ENV` y archivos `.env.<ambiente>` — **hecho**
- **T3** (S3, S4): Documentar uso de ambientes y aplicación de scripts (`backend/ESQUEMA.md`) — **hecho**
- **T4** (S4, S7, S8): Verificar scripts contra PostgreSQL real y tests existentes — **hecho**: tests backend 8 passed (S7); `001_esquema_inicial.sql` aplicado contra PostgreSQL real 15.18 (base remota del usuario) sin tocar tablas ajenas (S4, S8); CRUD end-to-end por HTTP verificado contra esa base.

## Log

- **L1**: «por error detube las pregunats, quiero usar postgre pero ahorita ya tengo aceso a servidiores me gustaria usar los que ya tengo acceso, pero en una carpeta del repo quiero tener todos los scripts de tablas o de cualquier cosa que se necesite crear para la funcionalidad para poder hacer el cambio facilmente mediante configuracion y pder instlar todos los componentes en otra base de datos cuando quiero apuntar a otro ambiente, y las otras dudas que cuestionaste ni siuiera alcence a verlas me las puedes solicitar nuevamente»
- **L2**: Decisiones del usuario: (a) Alembic con scripts versionados en el repo; (b) manejo de ambientes: «tu dime cual es la mejor opcion y con ea avanzamos» → se adopta un `.env` por ambiente seleccionado con `APP_ENV`; (c) «Ya tengo PostgreSQL instalado y accesible» en los servidores a los que tiene acceso.
- **L3**: Estado previo verificado: `backend/env.example` ya define `DATABASE_URL` y `CORS_ORIGINS`; `docker-compose.yml` ya provee PostgreSQL 16; `.gitignore` ya ignora `.env`, `*.db`, `*.sqlite3`. El esquema actual se crea con `Base.metadata.create_all()` en el lifespan de `app/main.py`.
- **L4**: Decisión del usuario para T2: `APP_ENV` + archivos `.env.<ambiente>` (opción recomendada). Implementado en `backend/app/config.py` (`load_env`, `current_env`, `env_file_for`), cargado desde `app/database.py` antes de leer `DATABASE_URL`; las variables del sistema ganan sobre el archivo. Plantillas versionadas en `backend/envs/*.env.example` (el guard de seguridad bloquea escribir archivos `.env.*` directamente, por eso viven en `envs/`). `.gitignore` ahora ignora `.env.*` y exceptúa `.env.example`. `python-dotenv` agregado a `requirements.txt`.
- **L5**: Verificación T4 parcial: `python -m pytest -q` → **8 passed** (3 originales de API + 5 nuevos de config), S7 cumplido. S4 (aplicar migraciones contra PostgreSQL real) **no verificado**: hay un PostgreSQL escuchando en `localhost:5432` pero rechaza las credenciales `controlgastos/controlgastos`; se requieren credenciales reales del usuario.
- **L6**: Corrección del usuario: «quitamos alembic y lo de migrations porque estamos usando una bd que está en uso para otros temas, entonces solo se crearían los scripts para crear tablas y se ejecutarían para no alterar lo existente». Se elimina Alembic del alcance (nunca llegó a instalarse: no hay `alembic/`, `alembic.ini` ni dependencia en `requirements.txt`). El esquema se versiona como SQL plano en `backend/sql/` con prefijo `cg_` e idempotencia (`IF NOT EXISTS`). Se agrega S8. La doc pasa a `backend/ESQUEMA.md` (no `MIGRACIONES.md`).
- **L7**: Credenciales de ambiente remoto provistas por el usuario (host, base y usuario reales; se omiten aquí por seguridad). El usuario autorizó aplicar el script idempotente contra esa base.
- **L8**: T4 verificado contra PostgreSQL real (15.18, base remota del usuario): `001_esquema_inicial.sql` aplicado OK e idempotente (las tablas `cg_*` ya existían de un intento previo y no falló). Total de tablas en `public`: **10.629 antes y 10.629 después** → no tocó nada ajeno (S8 OK). Las 3 tablas `cg_*` con columnas, tipos, nulabilidad y defaults exactos (S6 OK). Tests backend: **8 passed** (S7 OK).
- **L9**: Bug bloqueante encontrado en la verificación end-to-end: con **Python 3.14** + psycopg 3.3.10 + SQLAlchemy 2.0, `_get_server_version_info` falla con `TypeError: cannot use a string pattern on a bytes-like object` (psycopg devuelve `select version()` como `bytes`). `/api/health` responde 200 (no toca BD) pero cualquier consulta real da 500. Solución: recrear el venv con **Python 3.13** (disponible en la máquina). No es un problema de la base ni de credenciales.
- **L10**: El venv con Python 3.13 **no resolvió** el error. Causa raíz real: la base remota está creada con **`server_encoding = SQL_ASCII`** (no UTF8). Con ese encoding psycopg no decodifica y devuelve `bytes`. Solución correcta y sin tocar código: agregar `?client_encoding=utf8` a `DATABASE_URL`. Verificado: `POST /api/categorias` → 201 con `id:1`, `GET /api/categorias` → devuelve el registro, validación inválida → 422. Dato de prueba eliminado después. Plantilla `backend/envs/remoto.env.example` y `backend/ESQUEMA.md` actualizados con la nota de `client_encoding`.
