# PROGRESO — Control de Gastos

> Tablero de control. **Leer esto primero al reiniciar el trabajo.**
> Última actualización: 2025-12-15

## Cómo usar este archivo

- Cada subproceso tiene un checkbox. Se marca `[x]` **solo** cuando su verificación pasó.
- Al terminar cada paso: actualizar este archivo + el `todo` visible + Engram.
- Si el trabajo se corta, el primer `[ ]` sin marcar de la fase activa es el punto de reanudación.

---

## Estado global

| Fase | Descripción | Estado |
|---|---|---|
| **Fase 1** | Base de Datos y Catálogos (ABC) | ✅ COMPLETA |
| Fase 2 | Motor de Movimientos y Vista Anual | ⏳ No iniciada |
| Fase 3 | Lógica de Tarjetas de Crédito | ⏳ No iniciada |
| Fase 4 | Vista Mensual y Gráficas | ⏳ No iniciada |

**Punto de reanudación actual:** Fase 1 cerrada (commits `174052b`, `bb8197e`) → arranque de **Fase 2** (motor de movimientos y vista anual).

---

## FASE 1 — Base de Datos y Catálogos (ABC)

Feature doc: `odd/tasks/fase-1-catalogos-tarjetas.md`
Branch: `feat/fase-1-catalogos-tarjetas`

### 1.1 Infraestructura
- [x] `docker-compose.yml` con PostgreSQL
- [x] Estructura backend FastAPI + SQLModel (`backend/app/`)
- [x] `backend/requirements.txt` y `backend/env.example`

### 1.2 Backend CRUD
- [x] Modelos: `categorias`, `subcategorias`, `cuentas_tarjetas` (`app/models.py`)
- [x] Schemas Pydantic (`app/schemas.py`)
- [x] Endpoints CRUD (`app/main.py`)
- [x] Tests backend — **3 passed** (`backend/tests/test_api.py`)
- [x] Commit T1: `174052b`

### 1.3 Frontend Vue 3 + Vite + Tailwind
- [x] 1.3.1 `package.json`, `vite.config.js`, `index.html`, `manifest.webmanifest`
- [x] 1.3.2 `src/api.js` (cliente HTTP)
- [x] 1.3.3 `src/main.js`
- [x] 1.3.4 `src/App.vue` (componente raíz + menú navegación responsivo)
- [x] 1.3.5 Vistas ABC Catálogos (Categorías y Subcategorías)
- [x] 1.3.6 Vistas Tarjetas (Crédito y Débito)
- [x] 1.3.7 `npm install` + test frontend verde — **3 passed**

### 1.4 Verificación Fase 1
- [x] Backend tests verdes — **3 passed** (`pytest -q`)
- [x] Frontend tests verdes — **3 passed** (`vitest run`)
- [x] Build de producción verde — `vite build` OK
- [x] Menú navegable en PC y móvil (lateral `md:` / barra inferior fija)
- [x] Commit T2: `bb8197e`

---

## FASE 2 — Motor de Movimientos y Vista Anual
- [ ] Registro de movimientos (`EJECUTADO` / `PLANIFICADO`)
- [ ] Pantalla principal: línea de tiempo anual
- [ ] Cálculo de saldo acumulado
- [ ] Diferenciación visual por estado (color sólido vs. tenue/punteado)
- [ ] Acción rápida: confirmar `PLANIFICADO` → `EJECUTADO`

## FASE 3 — Lógica de Tarjetas de Crédito
- [ ] Cálculo automático de consumos por fecha de corte
- [ ] Generación/actualización de `PAGO_TARJETA` planificado
- [ ] Tarjetas de resumen en cabecera del Dashboard

## FASE 4 — Vista Mensual y Gráficas
- [ ] Filtro por mes y año
- [ ] Agrupación jerárquica Categoría → Subcategoría
- [ ] Balance Ingresos vs. Egresos
- [ ] Gráfica de distribución (Chart.js)

---

## Registro de incidentes

| Fecha | Qué pasó | Resolución |
|---|---|---|
| 2025-12-15 | Frontend cortado: `main.js` importaba `./App.vue` que nunca se creó; `node_modules` sin instalar | Resuelto: `App.vue` creado (523 líneas) y `node_modules` instalado; tests y build verdes |
