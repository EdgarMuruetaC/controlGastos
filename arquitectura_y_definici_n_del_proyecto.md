# Arquitectura y Definición: App de Control de Finanzas Personales

Documento de referencia con los requerimientos funcionales, decisiones de arquitectura, modelo de datos y plan de desarrollo por fases.

---

## 1. Requerimientos Funcionales

### Infraestructura y Acceso
* **Multiplataforma:** Ejecutable tanto en dispositivos móviles (celular) como en computadora (PC).
* **Despliegue:** Servidor local casero con base de datos PostgreSQL.
* **Concurrencia:** Aplicación personal diseñada para 1 o 2 usuarios simultáneos.

### Módulos y Pantallas
Menú de navegación adaptable (lateral en PC, barra inferior en móvil) con 4 secciones principales:

1. **Dashboard / Historial y Flujo Anual (Pantalla Principal):**
   * **Resumen de Tarjetas:** Vista condensada del estado de las tarjetas (saldo al corte, próximo pago, fecha límite) para tener el panorama completo en un solo lugar.
   * **Saldo y Línea de Tiempo Anual:** Visualización de todo el año donde cada ingreso suma y cada egreso resta de forma acumulada.
   * **Diferenciación Visual:** Distinción por colores entre movimientos ya ejecutados (pasado/presente) y movimientos planificados a futuro durante el resto del año.
2. **Resumen Mensual y Gráficas:**
   * Filtro por mes y año.
   * Totales agrupados por Categoría y Subcategoría.
   * Balance total de Ingresos vs. Egresos del mes.
   * Gráfica visual de distribución de gastos/ingresos.
3. **Tarjetas (Crédito y Débito):**
   * Administración de cuentas de débito/efectivo y tarjetas de crédito.
   * Control de fechas de corte, fechas de pago y cálculo automático del monto a pagar por periodo.
4. **Catálogos (ABC / CRUD):**
   * Gestión de Categorías y Subcategorías clasificadas por tipo (Ingreso o Egreso).

---

## 2. Decisiones de Arquitectura y Stack Técnico

Evaluación de las tecnologías propuestas frente a alternativas con menor curva de aprendizaje para un entorno casero:

* **Base de Datos:** **PostgreSQL**. Se mantiene por su integridad transaccional (ACID), manejo exacto de decimales (`NUMERIC`/`DECIMAL` para evitar errores de redondeo con flotantes) y bajo consumo de recursos mediante Docker.
* **Backend:** **FastAPI (Python)** con **SQLModel / SQLAlchemy** como alternativa recomendada frente a Spring Boot (Java). Reduce drásticamente el código repetitivo (*boilerplate*), aprovecha el conocimiento previo en Python, ofrece validación automática y genera documentación interactiva (Swagger). *(Nota: Spring Boot sigue siendo viable si se prefiere mantener el stack Java).*
* **Frontend:** **Web App Responsive con enfoque PWA (Progressive Web App)**. Permite desarrollar una sola interfaz que funciona en el navegador de PC y se instala como aplicación nativa en el celular ("Agregar a pantalla de inicio").
  * *Opciones de UI:* **HTMX + Jinja2 + TailwindCSS** (renderizado directo desde Python, curva de aprendizaje mínima) o **React / Vue + TailwindCSS**.
  * *Gráficas:* **Chart.js**.
* **Conectividad Remota (Opcional):** **Tailscale** en el servidor local y dispositivos móviles para acceder de forma segura fuera de casa sin abrir puertos en el router ni configurar IPs públicas.

---

## 3. Lógica de Negocio (Reglas del Dominio)

### A. Flujo Anual: Real vs. Planificado
Para evitar confusiones entre el dinero real disponible y las proyecciones futuras, cada transacción maneja un estado:
* **`EJECUTADO` (Color sólido):** Movimientos ya realizados. Afectan directamente el **Saldo Real Actual**.
* **`PLANIFICADO` (Color tenue / borde punteado):** Gastos o ingresos proyectados a futuro dentro del año. Afectan el **Saldo Proyectado** fila por fila hacia adelante. Al llegar su fecha, se confirman a `EJECUTADO` con un clic (permitiendo ajustar el monto final).

### B. Manejo de Tarjetas de Crédito vs. Débito
Para evitar duplicar gastos en los reportes mensuales y en el flujo de efectivo:
* **Débito / Efectivo:** Descuenta inmediatamente del saldo disponible en la fecha del movimiento.
* **Tarjeta de Crédito:**
  1. **Impacto en Reporte Mensual:** El consumo cuenta en el mes en que se realizó para el desglose de Categorías/Subcategorías.
  2. **Impacto en Flujo de Efectivo:** No resta efectivo al momento de la compra; se acumula en el periodo de corte vigente.
  3. **Cálculo de Corte y Pago:** El sistema agrupa los consumos entre el día posterior al corte anterior y el día de corte actual, generando o actualizando automáticamente un movimiento `PLANIFICADO` de tipo `PAGO_TARJETA` en la fecha límite de pago correspondiente. Ese pago sí descuenta del saldo disponible anual.

---

## 4. Modelo de Base de Datos (Esquema Base)

Estructura relacional mínima de 5 tablas en PostgreSQL:

1. **`categorias`**
   * `id` (PK)
   * `nombre` (VARCHAR)
   * `tipo` (ENUM: `INGRESO`, `EGRESO`)
   * `activo` (BOOLEAN)
2. **`subcategorias`**
   * `id` (PK)
   * `categoria_id` (FK -> `categorias.id`)
   * `nombre` (VARCHAR)
   * `activo` (BOOLEAN)
3. **`cuentas_tarjetas`**
   * `id` (PK)
   * `nombre` (VARCHAR)
   * `tipo` (ENUM: `DEBITO_EFECTIVO`, `CREDITO`)
   * `saldo_inicial` (NUMERIC)
   * `dia_corte` (INTEGER, nullable para débito)
   * `dia_pago` (INTEGER, nullable para débito)
   * `limite_credito` (NUMERIC, nullable para débito)
4. **`movimientos`**
   * `id` (PK)
   * `fecha` (DATE)
   * `concepto` (VARCHAR)
   * `monto` (NUMERIC)
   * `tipo` (ENUM: `INGRESO`, `EGRESO`, `PAGO_TARJETA`)
   * `estado` (ENUM: `PLANIFICADO`, `EJECUTADO`)
   * `subcategoria_id` (FK -> `subcategorias.id`)
   * `cuenta_id` (FK -> `cuentas_tarjetas.id`)
   * `periodo_tarjeta` (VARCHAR, ej. `"2026-04"`, para agrupar consumos por corte)
5. **`plantillas_recurrentes`** *(Opcional / Fase 2)*
   * `id` (PK)
   * `concepto` (VARCHAR)
   * `monto_estimado` (NUMERIC)
   * `dia_mes` (INTEGER)
   * `subcategoria_id` (FK)
   * `cuenta_id` (FK)
   * *Propósito:* Generar automáticamente los 12 registros `PLANIFICADO` del año para gastos o ingresos fijos.

---

## 5. Plan de Desarrollo por Fases

* **Fase 1: Base de Datos y Catálogos (ABC)**
  * Levantar contenedor de PostgreSQL y estructura base del backend.
  * Implementar CRUD de `categorias`, `subcategorias` y `cuentas_tarjetas`.
  * Crear el menú de navegación responsivo.
* **Fase 2: Motor de Movimientos y Vista Anual**
  * Implementar registro de movimientos (`EJECUTADO` y `PLANIFICADO`).
  * Desarrollar la pantalla principal con la línea de tiempo anual, cálculo de saldo acumulado y diferenciación visual por estado.
  * Agregar acción rápida para confirmar movimientos planificados a ejecutados.
* **Fase 3: Lógica de Tarjetas de Crédito**
  * Implementar el cálculo automático de consumos por fecha de corte.
  * Generar/actualizar la proyección de pago mensual en el flujo anual.
  * Mostrar tarjetas de resumen en la cabecera del Dashboard.
* **Fase 4: Vista Mensual y Gráficas**
  * Crear vista de filtro mensual con agrupación jerárquica (Categoría -> Subcategoría).
  * Integrar gráfica visual de distribución de gastos e ingresos.