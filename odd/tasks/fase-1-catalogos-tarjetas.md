# Feature: Fase 1 - Base de Datos, Catálogos y Tarjetas (ABC)
Status: done
Branch: feat/fase-1-catalogos-tarjetas

## Specs

- **S1**: El sistema debe permitir ejecutarse tanto en celular como en PC, conectándose a una base de datos PostgreSQL (`PostgreSQL directo (con variable DATABASE_URL)`) mediante un backend en Python (FastAPI + SQLModel/SQLAlchemy) y un frontend en Vue 3 (la alternativa de menor curva de aprendizaje entre React y Vue).
- **S2**: El sistema debe contar con un menú de navegación con las secciones definidas: historial/flujo anual, resumen mensual, sección de tarjetas de crédito y débito, y sección de ABC de catálogos.
- **S3**: La sección de ABC de catálogos debe permitir crear, listar, editar y activar/desactivar **Categorías** (con `nombre`, `tipo` [`INGRESO` | `EGRESO`], `activo`) y **Subcategorías** asociadas a una categoría (con `categoria_id`, `nombre`, `activo`).
- **S4**: La sección de **Tarjetas de crédito y débito** (`cuentas_tarjetas`) debe permitir crear, listar, editar y eliminar/desactivar cuentas de tipo `DEBITO_EFECTIVO` (con `nombre`, `saldo_inicial`, `activo`) y tarjetas de tipo `CREDITO` (con `nombre`, `limite_credito`, `dia_corte` [1-31], `dia_pago` [1-31], `activo`), validando que las tarjetas de crédito tengan día de corte y día de pago válidos.

## Tasks

- [x] **T1**: Inicializar estructura del repositorio, `docker-compose.yml` para PostgreSQL y backend Python FastAPI + SQLModel con endpoints CRUD y tests para Categorías, Subcategorías y Cuentas/Tarjetas (`S1`, `S3`, `S4`) — route: `gentle-ai-worker` — commit: `174052b`
- [x] **T2**: Crear frontend responsive (PC + Celular) en Vue 3 + Vite + TailwindCSS con menú de navegación y vistas completas de ABC de Catálogos (Categorías y Subcategorías) y Tarjetas (Crédito y Débito) conectadas a la API (`S1`, `S2`, `S3`, `S4`) — route: `gentle-ai-worker` — commit: pending
  - [x] **T2.1**: Andamiaje Vite + Tailwind + PWA (`package.json`, `vite.config.js`, `index.html`, `manifest.webmanifest`)
  - [x] **T2.2**: Cliente HTTP `src/api.js`
  - [x] **T2.3**: Punto de entrada `src/main.js`
  - [x] **T2.4**: Componente raíz `src/App.vue` con menú de navegación responsivo (lateral en PC, barra inferior en móvil) (`S2`)
  - [x] **T2.5**: Vista ABC Catálogos — Categorías y Subcategorías (`S3`)
  - [x] **T2.6**: Vista Tarjetas — Crédito y Débito (`S4`)
  - [x] **T2.7**: `npm install` + test frontend verde (`S1`) — **3 passed**

> **Estado:** Fase 1 completa y verificada. Pendiente: commit de T2.

## Log

- **L1**: "necesito definir una arquitectura, quiero crear una aplicacion que se pueda ejecutar tanto en celular como en una pc, quiero montar un servidor local en mi casa para que la bd sea postgre y la comunicacion se a traves de un servicio en springboot , eso si lo tengo bien definido , es algo sncillos solo quiero crear catalogos de categorias y subcategorias para controlar gastos para llegar un control de egresos e ingresos , quiero crear una vista que me de todo el año en el cual me diga saldo actual y cada gasto ingresado o entrada sumeuyreste y todo se vaya viendo , hay gastos planificados todo el año entonces quiero que se vizualice todo pero identificar lo que sigue o lo que ya paso con un color por ejemlplo , pero poder ver lo que esta planificado para todo el año , quiero llevar control de tarjetas de credito con su corte y la aplicacion calcule pagos y esto es la definicon para despues desarollar por pates ahora solo quiero una vista general , si postgre o springboot es muy rbusto para algo sencillo que no tendra mas ue 1 o dos clientes me puedes dar alternatibas conosco python y algo que pueda aprender que su curva sea sncilla y solo temas basicoa ya que no es muy compleja la ncecesidad que tengo , quiero un menu para seleccionar si quiero ver el historual , o la seccion de ABC de catalogos, la seccion de tarjetas credito y debito y en la pantalla princpial de historial de movimientos ver solo info resumida de de las tarjetas para en una sola vista ver todo el panorama , y en otra vista necesito ver por mes los todales de cada categoria subcategoria y ver el otal de igresos y egresos y si se puede una grafica, vamoa entone primero con definicion y despues con el desarrollo por partes"
- **L2**: "vamos con la fase 1 vamos a usar la la alternativa python  para el tema de backend y para darle un mejor diseño react o vue la de menor curca de aprendizaje , por esoas opciones nos vamos a ir , podemos avanzar"
- **L4**: Verificación Fase 1 (2025-12-15): backend `pytest` → **3 passed**; frontend `vitest run` → **3 passed**; `vite build` → OK (86.33 kB JS / 14.31 kB CSS). `App.vue` (523 líneas) contiene el menú responsivo y las 4 vistas. Fase 1 cerrada; pendiente commit de T2.
