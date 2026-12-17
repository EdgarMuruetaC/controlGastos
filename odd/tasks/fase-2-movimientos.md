# Feature: Movimientos con control de saldos y deuda de tarjetas

Registrar movimientos (gastos, ingresos, pagos de tarjeta, transferencias) eligiendo categoría, subcategoría y cuenta/tarjeta, con control de saldo en débito y acumulación de deuda en crédito.

## Specs

- **S1**: Debe existir una tabla `cg_movimientos` con: `id`, `fecha` (date, obligatoria), `concepto` (texto libre, obligatorio), `tipo` (enum: `GASTO`, `INGRESO`, `PAGO_TARJETA`, `TRANSFERENCIA`), `monto` (numeric(12,2), obligatorio, siempre positivo), `categoria_id` (FK opcional a `cg_categorias`), `subcategoria_id` (FK opcional a `cg_subcategorias`), `cuenta_id` (FK opcional a `cg_cuentas_tarjetas`), `cuenta_destino_id` (FK opcional, solo para `TRANSFERENCIA`), `notas` (texto opcional), `creado_en` (timestamp). El script SQL es idempotente y con prefijo `cg_` (S8 de la feature anterior sigue vigente).
- **S2**: Al registrar un movimiento, el usuario debe poder seleccionar categoría, subcategoría y la cuenta/tarjeta con la que paga. La subcategoría debe pertenecer a la categoría elegida; si no, la API responde 422.
- **S3**: Un `GASTO` o `INGRESO` con cuenta de tipo `DEBITO_EFECTIVO` modifica el saldo de esa cuenta: `GASTO` resta, `INGRESO` suma. El saldo de una cuenta es `saldo_inicial` + suma de sus movimientos.
- **S4**: Si un movimiento dejaría el saldo de una cuenta `DEBITO_EFECTIVO` en negativo, la API debe **rechazarlo** con un mensaje informativo claro (HTTP 422) y no debe grabar nada. Ejemplo de mensaje: «Saldo insuficiente en Bancoppel: disponible 500.00, el movimiento requiere 800.00.»
- **S5**: Las cuentas de tipo `CREDITO` **nunca bloquean** por saldo. Un `GASTO` con tarjeta de crédito **aumenta la deuda** de esa tarjeta; un `PAGO_TARJETA` la **reduce**.
- **S6**: Un `PAGO_TARJETA` requiere `cuenta_id` (origen, débito/efectivo) y `cuenta_destino_id` (la tarjeta de crédito). Resta el monto del saldo de la cuenta origen y reduce la deuda de la tarjeta destino. **No cuenta como gasto del día.**
- **S7**: Una `TRANSFERENCIA` requiere `cuenta_id` (origen) y `cuenta_destino_id` (destino). Resta del origen y suma al destino. **No cuenta como gasto del día.**
- **S8**: Debe existir un endpoint `GET /api/movimientos` que devuelva los movimientos ordenados por fecha descendente, con filtros opcionales por rango de fechas, tipo, categoría y cuenta.
- **S9**: Debe existir un endpoint `GET /api/resumen` que devuelva: (a) la **deuda total** de tarjetas de crédito y el desglose por tarjeta; (b) el **saldo por cuenta** de débito/efectivo. No se requiere mostrar "dinero disponible" total.
- **S10**: La vista principal del frontend debe mostrar los movimientos **agrupados por fecha**, con el monto y la cuenta usada, de forma similar a la hoja `movtos` del Excel del usuario.
- **S11**: El formulario de alta de movimiento debe permitir elegir tipo, fecha, concepto, categoría, subcategoría, monto y cuenta/tarjeta; al elegir `PAGO_TARJETA` o `TRANSFERENCIA` debe pedir también la cuenta destino.
- **S12**: Cuando la API rechaza un movimiento por saldo insuficiente (S4), el frontend debe mostrar el mensaje informativo y **no** agregar el movimiento a la lista.
- **S13**: Los 8 tests de backend existentes deben seguir pasando.
- **S14**: Cada movimiento muestra, en su propia tarjeta, el saldo que dejó en la cuenta que tocó (como la columna acumulada del Excel). Para cuentas de débito es el saldo resultante; para tarjetas de crédito es la deuda resultante.

## Tasks

- **T1** (S1): Script SQL `002_movimientos.sql` idempotente con la tabla `cg_movimientos` — **hecho** (aplicado a BD remota, 10.629 → 10.630 tablas)
- **T2** (S1, S2): Modelo `Movimiento` y schemas Pydantic con validación de subcategoría/categoría — **hecho**
- **T3** (S3, S4, S5, S6, S7): Lógica de saldos y deuda + endpoints CRUD de movimientos con validación de saldo — **hecho** (`backend/app/saldos.py`)
- **T4** (S8, S9): Endpoints de listado con filtros y de resumen (deuda + saldos) — **hecho**
- **T5** (S10, S11, S12): Vista de movimientos por fecha y formulario de alta en el frontend — **hecho**
- **T6** (S13): Verificar tests existentes y agregar tests de las reglas nuevas — **hecho** (14 tests nuevos en `backend/tests/test_movimientos.py`)
- **T7** (S14): Saldo corrido por movimiento (como la columna acumulada del Excel) — **hecho**

## Log

- **L1**: «analiza @docto/2027(1).xlsx la pestaña movtos ese control lo llevo de manera manual, lo que necesito ahora es llevar el control por medio de esta web, entonces lo que necesito es poder agregar movimientos con todos los datos necesarios para que en una parte me muestre por fecha así como el documento pero al agregar movimientos me seleccione categoría subcategoría y además que le indique con qué estoy pagando para también descontar el monto de la cuenta correspondiente»
- **L2**: «ok para entender mejor analiza la pestaña agrupado para que entiendas mejor y tu me des una opción de cómo llevar el control, porque en mi control actual también tengo dificultades, para ver los gastos que uso tarjeta porque en una parte quiero ver todos los movimientos pero no debe restar al día en caso de pagos de tarjetas quiero solo que se entienda, quiero tener un total de todo mi dinero en los movimientos quiero que sume los totales de mis tarjetas y cuentas y la 3 no entendí has una recomendación»
- **L3**: Análisis del Excel: hoja `movtos` con 270 movimientos (203 egresos, 49 ingresos, 18 ceros), columnas B=mes, C=fecha, D=concepto, E=monto (negativo=gasto), F=saldo acumulado. Hoja `agrupado` con una fila por mes y bloques: Resumen (Ingresos/Egresos/con Tarjeta/Sin Tarjeta/Acumulado), Ingresos, Egresos Casa, Ocio, Ocasional, BB, y Tarjetas (Nu, NuNallely, Cya, Lverpool, BBva, Plata, Bancoppel, MercPago, TotalCredito). Hallazgo: los pagos a tarjeta se cuentan dos veces (al comprar y al pagar), por eso el usuario necesita separar `con Tarjeta` de `Sin Tarjeta`.
- **L4**: Decisiones del usuario: (a) modelo completo con deuda separada para tarjetas de crédito; (b) «no necesito ver el disponible, solo me interesa saber la deuda de las tarjetas que son crédito»; (c) «las tarjetas de débito si llegan a 0 no debe dejar agregar movimiento»; (d) «empezaremos de 0, el excel solo es el año pasado, este año empezaremos de 0 y más adelante te mandaré lo que llevo para que vayas agregando todos los movimientos».
- **L5**: Regla de bloqueo confirmada: «A, correcto no deja agregar el movimiento, mensaje informativo y que no deje; no en tarjetas, que no bloquee». Es decir: débito/efectivo bloquea si el saldo quedaría negativo (con mensaje informativo); crédito nunca bloquea.
- **L6**: Verificación end-to-end contra PostgreSQL real: gasto débito resta saldo; gasto débito excedido devuelve 422 con «Saldo insuficiente en Bancoppel: disponible 15581.88, el movimiento requiere 999999.00.»; gasto crédito no bloquea y sube la deuda; pago de tarjeta baja saldo y deuda sin contar como gasto. Datos de prueba eliminados después.
- **L7**: «por que si ya se termino la fase 2 en la opcion flujo anual tiene la leyecnda La línea de tiempo anual con saldo acumulado llega en la Fase 2.» — El cartel era un placeholder de la Fase 1 que quedó obsoleto: el resumen de tarjetas ya vive en Movimientos y la línea de tiempo con saldo acumulado es justamente lo que hace Movimientos. Decisión del usuario: **eliminar la sección Flujo Anual** del menú.
- **L8**: «en movimientos como en excel cada movimiento ya sea sume o reste tambien quiero ver ese movimiento que saldo general dejo en el mismo card del movimiento en si» — Se agrega S14: cada movimiento muestra el saldo que dejó en la cuenta que tocó (para débito, el saldo; para crédito, la deuda resultante).
