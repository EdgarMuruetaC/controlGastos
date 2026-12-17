<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from './api.js'

const seccionActiva = ref('movimientos')

const secciones = [
  { id: 'movimientos', label: 'Movimientos', icono: '🧾' },
  { id: 'historial', label: 'Flujo Anual', icono: '📈' },
  { id: 'mensual', label: 'Resumen Mensual', icono: '📊' },
  { id: 'tarjetas', label: 'Tarjetas y Cuentas', icono: '💳' },
  { id: 'catalogos', label: 'Catálogos (ABC)', icono: '🗂️' }
]

const categorias = ref([])
const cuentas = ref([])
const movimientos = ref([])
const resumen = ref(null)
const cargando = ref(false)
const error = ref('')
const mensajeExito = ref('')

const categoriasIngreso = computed(() =>
  categorias.value.filter((c) => c.tipo === 'INGRESO')
)
const categoriasEgreso = computed(() =>
  categorias.value.filter((c) => c.tipo === 'EGRESO')
)

const tarjetasCredito = computed(() =>
  cuentas.value.filter((c) => c.tipo === 'CREDITO')
)
const cuentasDebito = computed(() =>
  cuentas.value.filter((c) => c.tipo === 'DEBITO_EFECTIVO')
)

async function cargarDatos() {
  cargando.value = true
  error.value = ''
  try {
    const [cats, cuentasData, movs, res] = await Promise.all([
      api.listarCategorias(),
      api.listarCuentasTarjetas(),
      api.listarMovimientos(),
      api.obtenerResumen()
    ])
    categorias.value = cats
    cuentas.value = cuentasData
    movimientos.value = movs
    resumen.value = res
  } catch (e) {
    error.value = e.message
  } finally {
    cargando.value = false
  }
}

onMounted(cargarDatos)

// --- Catálogos ---
const nuevaCategoria = ref({ nombre: '', tipo: 'EGRESO' })
const nuevaSubcategoria = ref({ categoria_id: '', nombre: '' })

async function crearCategoria() {
  if (!nuevaCategoria.value.nombre.trim()) return
  try {
    await api.crearCategoria({
      nombre: nuevaCategoria.value.nombre,
      tipo: nuevaCategoria.value.tipo,
      activo: true
    })
    nuevaCategoria.value = { nombre: '', tipo: 'EGRESO' }
    await cargarDatos()
  } catch (e) {
    error.value = e.message
  }
}

async function crearSubcategoria() {
  if (!nuevaSubcategoria.value.nombre.trim() || !nuevaSubcategoria.value.categoria_id) return
  try {
    await api.crearSubcategoria({
      categoria_id: Number(nuevaSubcategoria.value.categoria_id),
      nombre: nuevaSubcategoria.value.nombre,
      activo: true
    })
    nuevaSubcategoria.value = { categoria_id: '', nombre: '' }
    await cargarDatos()
  } catch (e) {
    error.value = e.message
  }
}

async function alternarCategoria(cat) {
  try {
    await api.actualizarCategoria(cat.id, {
      nombre: cat.nombre,
      tipo: cat.tipo,
      activo: !cat.activo
    })
    await cargarDatos()
  } catch (e) {
    error.value = e.message
  }
}

async function alternarSubcategoria(sub) {
  try {
    await api.actualizarSubcategoria(sub.id, {
      categoria_id: sub.categoria_id,
      nombre: sub.nombre,
      activo: !sub.activo
    })
    await cargarDatos()
  } catch (e) {
    error.value = e.message
  }
}

// --- Tarjetas y Cuentas ---
const nuevaCuenta = ref({
  nombre: '',
  tipo: 'DEBITO_EFECTIVO',
  saldo_inicial: '0',
  limite_credito: '',
  dia_corte: '',
  dia_pago: ''
})

async function crearCuenta() {
  if (!nuevaCuenta.value.nombre.trim()) return
  const esCredito = nuevaCuenta.value.tipo === 'CREDITO'
  const payload = {
    nombre: nuevaCuenta.value.nombre,
    tipo: nuevaCuenta.value.tipo,
    saldo_inicial: Number(nuevaCuenta.value.saldo_inicial || 0),
    activo: true,
    limite_credito: esCredito ? Number(nuevaCuenta.value.limite_credito || 0) : null,
    dia_corte: esCredito ? Number(nuevaCuenta.value.dia_corte) : null,
    dia_pago: esCredito ? Number(nuevaCuenta.value.dia_pago) : null
  }
  try {
    await api.crearCuentaTarjeta(payload)
    nuevaCuenta.value = {
      nombre: '',
      tipo: 'DEBITO_EFECTIVO',
      saldo_inicial: '0',
      limite_credito: '',
      dia_corte: '',
      dia_pago: ''
    }
    await cargarDatos()
  } catch (e) {
    error.value = e.message
  }
}

async function alternarCuenta(cuenta) {
  try {
    await api.actualizarCuentaTarjeta(cuenta.id, {
      nombre: cuenta.nombre,
      tipo: cuenta.tipo,
      saldo_inicial: Number(cuenta.saldo_inicial),
      limite_credito: cuenta.limite_credito === null ? null : Number(cuenta.limite_credito),
      dia_corte: cuenta.dia_corte,
      dia_pago: cuenta.dia_pago,
      activo: !cuenta.activo
    })
    await cargarDatos()
  } catch (e) {
    error.value = e.message
  }
}

function formatearMoneda(valor) {
  const numero = Number(valor || 0)
  return numero.toLocaleString('es-MX', { style: 'currency', currency: 'MXN' })
}

// --- Movimientos ---
const TIPOS_MOVIMIENTO = [
  { valor: 'GASTO', etiqueta: 'Gasto' },
  { valor: 'INGRESO', etiqueta: 'Ingreso' },
  { valor: 'PAGO_TARJETA', etiqueta: 'Pago de tarjeta' },
  { valor: 'TRANSFERENCIA', etiqueta: 'Transferencia' }
]

const nuevoMovimiento = ref({
  fecha: new Date().toISOString().slice(0, 10),
  concepto: '',
  tipo: 'GASTO',
  monto: '',
  categoria_id: '',
  subcategoria_id: '',
  cuenta_id: '',
  cuenta_destino_id: '',
  notas: ''
})

const requiereDestino = computed(() =>
  ['PAGO_TARJETA', 'TRANSFERENCIA'].includes(nuevoMovimiento.value.tipo)
)

const categoriasDisponibles = computed(() => {
  const tipo = nuevoMovimiento.value.tipo
  if (tipo === 'INGRESO') return categorias.value.filter((c) => c.tipo === 'INGRESO')
  if (tipo === 'GASTO') return categorias.value.filter((c) => c.tipo === 'EGRESO')
  return categorias.value
})

const subcategoriasDisponibles = computed(() => {
  const cat = categorias.value.find(
    (c) => c.id === Number(nuevoMovimiento.value.categoria_id)
  )
  return cat ? cat.subcategorias : []
})

const cuentasOrigen = computed(() => {
  if (nuevoMovimiento.value.tipo === 'PAGO_TARJETA') return cuentasDebito.value
  return cuentas.value
})

const cuentasDestino = computed(() => {
  if (nuevoMovimiento.value.tipo === 'PAGO_TARJETA') return tarjetasCredito.value
  return cuentas.value
})

function alCambiarTipo() {
  nuevoMovimiento.value.categoria_id = ''
  nuevoMovimiento.value.subcategoria_id = ''
  nuevoMovimiento.value.cuenta_destino_id = ''
}

function alCambiarCategoria() {
  nuevoMovimiento.value.subcategoria_id = ''
}

async function crearMovimiento() {
  error.value = ''
  mensajeExito.value = ''
  const m = nuevoMovimiento.value
  if (!m.concepto.trim() || !m.monto) {
    error.value = 'El concepto y el monto son obligatorios.'
    return
  }
  const payload = {
    fecha: m.fecha,
    concepto: m.concepto,
    tipo: m.tipo,
    monto: Number(m.monto),
    categoria_id: m.categoria_id ? Number(m.categoria_id) : null,
    subcategoria_id: m.subcategoria_id ? Number(m.subcategoria_id) : null,
    cuenta_id: m.cuenta_id ? Number(m.cuenta_id) : null,
    cuenta_destino_id: m.cuenta_destino_id ? Number(m.cuenta_destino_id) : null,
    notas: m.notas || null
  }
  try {
    await api.crearMovimiento(payload)
    mensajeExito.value = 'Movimiento registrado.'
    nuevoMovimiento.value = {
      fecha: m.fecha,
      concepto: '',
      tipo: m.tipo,
      monto: '',
      categoria_id: '',
      subcategoria_id: '',
      cuenta_id: m.cuenta_id,
      cuenta_destino_id: '',
      notas: ''
    }
    await cargarDatos()
  } catch (e) {
    // S12: el mensaje de la API se muestra y el movimiento NO se agrega.
    error.value = e.message
  }
}

async function eliminarMovimiento(mov) {
  try {
    await api.eliminarMovimiento(mov.id)
    await cargarDatos()
  } catch (e) {
    error.value = e.message
  }
}

function nombreCuenta(id) {
  const c = cuentas.value.find((x) => x.id === id)
  return c ? c.nombre : '—'
}

function etiquetaTipo(tipo) {
  const t = TIPOS_MOVIMIENTO.find((x) => x.valor === tipo)
  return t ? t.etiqueta : tipo
}

// S10: agrupar movimientos por fecha
const movimientosPorFecha = computed(() => {
  const grupos = new Map()
  for (const mov of movimientos.value) {
    if (!grupos.has(mov.fecha)) grupos.set(mov.fecha, [])
    grupos.get(mov.fecha).push(mov)
  }
  return Array.from(grupos.entries()).map(([fecha, items]) => ({
    fecha,
    items,
    total: items.reduce((acc, m) => {
      if (m.tipo === 'INGRESO') return acc + Number(m.monto)
      if (m.tipo === 'GASTO') return acc - Number(m.monto)
      return acc
    }, 0)
  }))
})

function formatearFecha(iso) {
  const [a, m, d] = iso.split('-')
  return `${d}/${m}/${a}`
}
</script>

<template>
  <div class="min-h-screen flex flex-col md:flex-row bg-slate-50">
    <!-- Navegación: lateral en PC, barra inferior en móvil -->
    <nav
      class="order-last md:order-first md:w-64 md:min-h-screen bg-slate-900 text-slate-100
             fixed bottom-0 left-0 right-0 md:static flex md:flex-col
             border-t md:border-t-0 md:border-r border-slate-700 z-10"
    >
      <div class="hidden md:block px-5 py-6 border-b border-slate-700">
        <h1 class="text-lg font-semibold tracking-tight">Control de Gastos</h1>
        <p class="text-xs text-slate-400 mt-1">Finanzas personales</p>
      </div>
      <ul class="flex md:flex-col flex-1 md:flex-none">
        <li v-for="s in secciones" :key="s.id" class="flex-1 md:flex-none">
          <button
            :data-testid="`nav-${s.id}`"
            class="w-full flex flex-col md:flex-row items-center gap-1 md:gap-3
                   px-2 py-3 md:px-5 md:py-3 text-xs md:text-sm transition-colors"
            :class="seccionActiva === s.id
              ? 'bg-slate-700 text-white md:border-l-4 md:border-sky-400'
              : 'text-slate-300 hover:bg-slate-800'"
            @click="seccionActiva = s.id"
          >
            <span class="text-lg md:text-base">{{ s.icono }}</span>
            <span class="text-center md:text-left leading-tight">{{ s.label }}</span>
          </button>
        </li>
      </ul>
    </nav>

    <!-- Contenido -->
    <main class="flex-1 p-4 md:p-8 pb-24 md:pb-8 max-w-6xl mx-auto w-full">
      <div v-if="error" class="mb-4 rounded-lg bg-red-50 border border-red-200 text-red-700 px-4 py-3 text-sm">
        {{ error }}
      </div>
      <div v-if="mensajeExito" class="mb-4 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-700 px-4 py-3 text-sm">
        {{ mensajeExito }}
      </div>

      <!-- 0. Movimientos -->
      <section v-if="seccionActiva === 'movimientos'">
        <h2 class="text-2xl font-semibold mb-1">Movimientos</h2>
        <p class="text-sm text-slate-500 mb-6">Registrá tus gastos, ingresos, pagos de tarjeta y transferencias.</p>

        <!-- Resumen: deuda de tarjetas + saldo por cuenta (S9) -->
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 mb-6">
          <article class="rounded-xl bg-amber-50 border border-amber-200 p-4">
            <p class="text-xs uppercase tracking-wide text-amber-700">Deuda total tarjetas</p>
            <p data-testid="deuda-total" class="text-2xl font-semibold text-amber-900 mt-1">
              {{ formatearMoneda(resumen?.deuda_total_tarjetas) }}
            </p>
            <ul class="mt-2 space-y-0.5">
              <li
                v-for="t in resumen?.deuda_por_tarjeta || []"
                :key="t.cuenta_id"
                class="flex justify-between text-xs text-amber-800"
              >
                <span>{{ t.nombre }}</span>
                <span>{{ formatearMoneda(t.deuda) }}</span>
              </li>
            </ul>
          </article>
          <article
            v-for="c in resumen?.saldo_por_cuenta || []"
            :key="c.cuenta_id"
            class="rounded-xl bg-white border border-slate-200 p-4"
          >
            <p class="text-xs uppercase tracking-wide text-slate-500">{{ c.nombre }}</p>
            <p class="text-2xl font-semibold text-slate-800 mt-1">{{ formatearMoneda(c.saldo) }}</p>
          </article>
        </div>

        <!-- Formulario de alta (S11) -->
        <form
          data-testid="form-movimiento"
          class="rounded-xl bg-white border border-slate-200 p-4 mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3"
          @submit.prevent="crearMovimiento"
        >
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Fecha</span>
            <input
              data-testid="input-mov-fecha"
              v-model="nuevoMovimiento.fecha"
              type="date"
              class="rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Tipo</span>
            <select
              data-testid="select-mov-tipo"
              v-model="nuevoMovimiento.tipo"
              class="rounded-lg border border-slate-300 px-3 py-2"
              @change="alCambiarTipo"
            >
              <option v-for="t in TIPOS_MOVIMIENTO" :key="t.valor" :value="t.valor">
                {{ t.etiqueta }}
              </option>
            </select>
          </label>
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Monto</span>
            <input
              data-testid="input-mov-monto"
              v-model="nuevoMovimiento.monto"
              type="number"
              step="0.01"
              min="0.01"
              class="rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>
          <label class="flex flex-col gap-1 text-sm sm:col-span-2">
            <span class="text-slate-600">Concepto</span>
            <input
              data-testid="input-mov-concepto"
              v-model="nuevoMovimiento.concepto"
              class="rounded-lg border border-slate-300 px-3 py-2"
              placeholder="Ej. Mandado"
            />
          </label>
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Categoría</span>
            <select
              data-testid="select-mov-categoria"
              v-model="nuevoMovimiento.categoria_id"
              class="rounded-lg border border-slate-300 px-3 py-2"
              @change="alCambiarCategoria"
            >
              <option value="">Sin categoría</option>
              <option v-for="c in categoriasDisponibles" :key="c.id" :value="c.id">{{ c.nombre }}</option>
            </select>
          </label>
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Subcategoría</span>
            <select
              data-testid="select-mov-subcategoria"
              v-model="nuevoMovimiento.subcategoria_id"
              class="rounded-lg border border-slate-300 px-3 py-2"
              :disabled="!subcategoriasDisponibles.length"
            >
              <option value="">Sin subcategoría</option>
              <option v-for="s in subcategoriasDisponibles" :key="s.id" :value="s.id">{{ s.nombre }}</option>
            </select>
          </label>
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">
              {{ requiereDestino ? 'Cuenta de origen' : 'Cuenta / Tarjeta' }}
            </span>
            <select
              data-testid="select-mov-cuenta"
              v-model="nuevoMovimiento.cuenta_id"
              class="rounded-lg border border-slate-300 px-3 py-2"
            >
              <option value="">Seleccioná…</option>
              <option v-for="c in cuentasOrigen" :key="c.id" :value="c.id">{{ c.nombre }}</option>
            </select>
          </label>
          <label v-if="requiereDestino" class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">
              {{ nuevoMovimiento.tipo === 'PAGO_TARJETA' ? 'Tarjeta a pagar' : 'Cuenta destino' }}
            </span>
            <select
              data-testid="select-mov-destino"
              v-model="nuevoMovimiento.cuenta_destino_id"
              class="rounded-lg border border-slate-300 px-3 py-2"
            >
              <option value="">Seleccioná…</option>
              <option v-for="c in cuentasDestino" :key="c.id" :value="c.id">{{ c.nombre }}</option>
            </select>
          </label>
          <div class="sm:col-span-2 lg:col-span-3">
            <button
              data-testid="btn-guardar-movimiento"
              type="submit"
              class="rounded-lg bg-slate-900 text-white px-4 py-2 text-sm font-medium hover:bg-slate-700"
            >
              Registrar movimiento
            </button>
          </div>
        </form>

        <!-- Lista agrupada por fecha (S10) -->
        <div class="space-y-4">
          <article
            v-for="grupo in movimientosPorFecha"
            :key="grupo.fecha"
            class="rounded-xl bg-white border border-slate-200 overflow-hidden"
          >
            <header class="flex items-center justify-between bg-slate-100 px-4 py-2">
              <span class="text-sm font-semibold text-slate-700">{{ formatearFecha(grupo.fecha) }}</span>
              <span
                class="text-sm font-medium"
                :class="grupo.total >= 0 ? 'text-emerald-600' : 'text-rose-600'"
              >
                {{ formatearMoneda(grupo.total) }}
              </span>
            </header>
            <ul class="divide-y divide-slate-100">
              <li
                v-for="m in grupo.items"
                :key="m.id"
                class="flex items-center justify-between px-4 py-3 gap-3"
              >
                <div class="min-w-0">
                  <p class="text-sm font-medium text-slate-800 truncate">{{ m.concepto }}</p>
                  <p class="text-xs text-slate-500">
                    {{ etiquetaTipo(m.tipo) }} · {{ nombreCuenta(m.cuenta_id) }}
                    <template v-if="m.cuenta_destino_id"> → {{ nombreCuenta(m.cuenta_destino_id) }}</template>
                  </p>
                </div>
                <div class="flex items-center gap-3 shrink-0">
                  <span
                    class="text-sm font-semibold"
                    :class="m.tipo === 'INGRESO' ? 'text-emerald-600' : m.tipo === 'GASTO' ? 'text-rose-600' : 'text-slate-500'"
                  >
                    {{ m.tipo === 'INGRESO' ? '+' : m.tipo === 'GASTO' ? '−' : '' }}{{ formatearMoneda(m.monto) }}
                  </span>
                  <button
                    class="text-xs text-slate-400 underline hover:text-rose-600"
                    @click="eliminarMovimiento(m)"
                  >
                    Eliminar
                  </button>
                </div>
              </li>
            </ul>
          </article>
          <p v-if="!movimientosPorFecha.length" class="text-sm text-slate-400 text-center py-8">
            Todavía no hay movimientos registrados.
          </p>
        </div>
      </section>

      <!-- 1. Flujo Anual / Historial -->
      <section v-else-if="seccionActiva === 'historial'">
        <h2 class="text-2xl font-semibold mb-1">Flujo Anual</h2>
        <p class="text-sm text-slate-500 mb-6">Panorama general del año y estado de tus tarjetas.</p>

        <h3 class="text-sm font-semibold uppercase tracking-wide text-slate-500 mb-3">Resumen de Tarjetas</h3>
        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <article
            v-for="c in cuentas"
            :key="c.id"
            class="rounded-xl bg-white border border-slate-200 p-4 shadow-sm"
          >
            <div class="flex items-start justify-between">
              <h4 class="font-medium">{{ c.nombre }}</h4>
              <span
                class="text-[10px] uppercase tracking-wide rounded-full px-2 py-0.5"
                :class="c.tipo === 'CREDITO' ? 'bg-amber-100 text-amber-700' : 'bg-emerald-100 text-emerald-700'"
              >
                {{ c.tipo === 'CREDITO' ? 'Crédito' : 'Débito' }}
              </span>
            </div>
            <p class="text-xs text-slate-500 mt-2">Saldo inicial: {{ formatearMoneda(c.saldo_inicial) }}</p>
            <template v-if="c.tipo === 'CREDITO'">
              <p class="text-xs text-slate-500">Límite: {{ formatearMoneda(c.limite_credito) }}</p>
              <p class="text-xs text-slate-600 mt-1">Corte: día {{ c.dia_corte }}</p>
              <p class="text-xs text-slate-600">Pago: día {{ c.dia_pago }}</p>
            </template>
          </article>
          <p v-if="!cuentas.length" class="text-sm text-slate-400">Sin cuentas registradas.</p>
        </div>

        <div class="mt-8 rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
          <p class="text-slate-500 text-sm">
            La línea de tiempo anual con saldo acumulado llega en la <strong>Fase 2</strong>.
          </p>
        </div>
      </section>

      <!-- 2. Resumen Mensual -->
      <section v-else-if="seccionActiva === 'mensual'">
        <h2 class="text-2xl font-semibold mb-1">Resumen Mensual</h2>
        <p class="text-sm text-slate-500 mb-6">Totales por categoría y subcategoría.</p>
        <div class="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-center">
          <p class="text-slate-500 text-sm">
            Disponible en la <strong>Fase 4</strong>.
          </p>
        </div>
      </section>

      <!-- 3. Tarjetas y Cuentas -->
      <section v-else-if="seccionActiva === 'tarjetas'">
        <h2 class="text-2xl font-semibold mb-1">Tarjetas y Cuentas</h2>
        <p class="text-sm text-slate-500 mb-6">Administrá tus cuentas de débito/efectivo y tarjetas de crédito.</p>

        <form
          data-testid="form-cuenta"
          class="rounded-xl bg-white border border-slate-200 p-4 mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-3"
          @submit.prevent="crearCuenta"
        >
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Nombre</span>
            <input
              data-testid="input-cuenta-nombre"
              v-model="nuevaCuenta.nombre"
              class="rounded-lg border border-slate-300 px-3 py-2"
              placeholder="Ej. Visa Oro"
            />
          </label>
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Tipo</span>
            <select
              data-testid="select-cuenta-tipo"
              v-model="nuevaCuenta.tipo"
              class="rounded-lg border border-slate-300 px-3 py-2"
            >
              <option value="DEBITO_EFECTIVO">Débito / Efectivo</option>
              <option value="CREDITO">Crédito</option>
            </select>
          </label>
          <label class="flex flex-col gap-1 text-sm">
            <span class="text-slate-600">Saldo inicial</span>
            <input
              data-testid="input-cuenta-saldo"
              v-model="nuevaCuenta.saldo_inicial"
              type="number"
              step="0.01"
              class="rounded-lg border border-slate-300 px-3 py-2"
            />
          </label>
          <template v-if="nuevaCuenta.tipo === 'CREDITO'">
            <label class="flex flex-col gap-1 text-sm">
              <span class="text-slate-600">Límite de crédito</span>
              <input
                data-testid="input-cuenta-limite"
                v-model="nuevaCuenta.limite_credito"
                type="number"
                step="0.01"
                class="rounded-lg border border-slate-300 px-3 py-2"
              />
            </label>
            <label class="flex flex-col gap-1 text-sm">
              <span class="text-slate-600">Día de corte (1-31)</span>
              <input
                data-testid="input-cuenta-corte"
                v-model="nuevaCuenta.dia_corte"
                type="number"
                min="1"
                max="31"
                class="rounded-lg border border-slate-300 px-3 py-2"
              />
            </label>
            <label class="flex flex-col gap-1 text-sm">
              <span class="text-slate-600">Día de pago (1-31)</span>
              <input
                data-testid="input-cuenta-pago"
                v-model="nuevaCuenta.dia_pago"
                type="number"
                min="1"
                max="31"
                class="rounded-lg border border-slate-300 px-3 py-2"
              />
            </label>
          </template>
          <div class="sm:col-span-2 lg:col-span-3">
            <button
              type="submit"
              class="rounded-lg bg-slate-900 text-white px-4 py-2 text-sm font-medium hover:bg-slate-700"
            >
              Agregar
            </button>
          </div>
        </form>

        <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          <article
            v-for="c in cuentas"
            :key="c.id"
            class="rounded-xl bg-white border border-slate-200 p-4 shadow-sm"
            :class="{ 'opacity-50': !c.activo }"
          >
            <div class="flex items-start justify-between">
              <h4 class="font-medium">{{ c.nombre }}</h4>
              <span
                class="text-[10px] uppercase tracking-wide rounded-full px-2 py-0.5"
                :class="c.tipo === 'CREDITO' ? 'bg-amber-100 text-amber-700' : 'bg-emerald-100 text-emerald-700'"
              >
                {{ c.tipo === 'CREDITO' ? 'Crédito' : 'Débito' }}
              </span>
            </div>
            <p class="text-xs text-slate-500 mt-2">Saldo inicial: {{ formatearMoneda(c.saldo_inicial) }}</p>
            <template v-if="c.tipo === 'CREDITO'">
              <p class="text-xs text-slate-500">Límite: {{ formatearMoneda(c.limite_credito) }}</p>
              <p class="text-xs text-slate-600 mt-1">Corte: día {{ c.dia_corte }}</p>
              <p class="text-xs text-slate-600">Pago: día {{ c.dia_pago }}</p>
            </template>
            <button
              class="mt-3 text-xs text-slate-500 underline hover:text-slate-800"
              @click="alternarCuenta(c)"
            >
              {{ c.activo ? 'Desactivar' : 'Activar' }}
            </button>
          </article>
        </div>
      </section>

      <!-- 4. Catálogos (ABC) -->
      <section v-else-if="seccionActiva === 'catalogos'">
        <h2 class="text-2xl font-semibold mb-1">Catálogos (ABC)</h2>
        <p class="text-sm text-slate-500 mb-6">Categorías y subcategorías de ingresos y egresos.</p>

        <div class="grid gap-6 lg:grid-cols-2">
          <form
            data-testid="form-categoria"
            class="rounded-xl bg-white border border-slate-200 p-4 grid gap-3 sm:grid-cols-2"
            @submit.prevent="crearCategoria"
          >
            <h3 class="sm:col-span-2 font-medium text-sm text-slate-700">Nueva categoría</h3>
            <label class="flex flex-col gap-1 text-sm">
              <span class="text-slate-600">Nombre</span>
              <input
                data-testid="input-categoria-nombre"
                v-model="nuevaCategoria.nombre"
                class="rounded-lg border border-slate-300 px-3 py-2"
                placeholder="Ej. Transporte"
              />
            </label>
            <label class="flex flex-col gap-1 text-sm">
              <span class="text-slate-600">Tipo</span>
              <select
                data-testid="select-categoria-tipo"
                v-model="nuevaCategoria.tipo"
                class="rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value="EGRESO">Egreso</option>
                <option value="INGRESO">Ingreso</option>
              </select>
            </label>
            <div class="sm:col-span-2">
              <button
                type="submit"
                class="rounded-lg bg-slate-900 text-white px-4 py-2 text-sm font-medium hover:bg-slate-700"
              >
                Agregar categoría
              </button>
            </div>
          </form>

          <form
            data-testid="form-subcategoria"
            class="rounded-xl bg-white border border-slate-200 p-4 grid gap-3 sm:grid-cols-2"
            @submit.prevent="crearSubcategoria"
          >
            <h3 class="sm:col-span-2 font-medium text-sm text-slate-700">Nueva subcategoría</h3>
            <label class="flex flex-col gap-1 text-sm">
              <span class="text-slate-600">Categoría</span>
              <select
                data-testid="select-subcategoria-categoria"
                v-model="nuevaSubcategoria.categoria_id"
                class="rounded-lg border border-slate-300 px-3 py-2"
              >
                <option value="">Seleccioná…</option>
                <option v-for="c in categorias" :key="c.id" :value="c.id">{{ c.nombre }}</option>
              </select>
            </label>
            <label class="flex flex-col gap-1 text-sm">
              <span class="text-slate-600">Nombre</span>
              <input
                data-testid="input-subcategoria-nombre"
                v-model="nuevaSubcategoria.nombre"
                class="rounded-lg border border-slate-300 px-3 py-2"
                placeholder="Ej. Nafta"
              />
            </label>
            <div class="sm:col-span-2">
              <button
                type="submit"
                class="rounded-lg bg-slate-900 text-white px-4 py-2 text-sm font-medium hover:bg-slate-700"
              >
                Agregar subcategoría
              </button>
            </div>
          </form>
        </div>

        <div class="mt-6 grid gap-6 lg:grid-cols-2">
          <div>
            <h3 class="text-sm font-semibold uppercase tracking-wide text-emerald-600 mb-3">Ingresos</h3>
            <ul class="space-y-3">
              <li
                v-for="c in categoriasIngreso"
                :key="c.id"
                class="rounded-xl bg-white border border-slate-200 p-4"
                :class="{ 'opacity-50': !c.activo }"
              >
                <div class="flex items-center justify-between">
                  <span class="font-medium">{{ c.nombre }}</span>
                  <button class="text-xs text-slate-500 underline" @click="alternarCategoria(c)">
                    {{ c.activo ? 'Desactivar' : 'Activar' }}
                  </button>
                </div>
                <ul class="mt-2 space-y-1">
                  <li
                    v-for="s in c.subcategorias"
                    :key="s.id"
                    class="flex items-center justify-between text-sm text-slate-600"
                    :class="{ 'opacity-50': !s.activo }"
                  >
                    <span>— {{ s.nombre }}</span>
                    <button class="text-xs text-slate-400 underline" @click="alternarSubcategoria(s)">
                      {{ s.activo ? 'Desactivar' : 'Activar' }}
                    </button>
                  </li>
                </ul>
              </li>
              <li v-if="!categoriasIngreso.length" class="text-sm text-slate-400">Sin categorías de ingreso.</li>
            </ul>
          </div>

          <div>
            <h3 class="text-sm font-semibold uppercase tracking-wide text-rose-600 mb-3">Egresos</h3>
            <ul class="space-y-3">
              <li
                v-for="c in categoriasEgreso"
                :key="c.id"
                class="rounded-xl bg-white border border-slate-200 p-4"
                :class="{ 'opacity-50': !c.activo }"
              >
                <div class="flex items-center justify-between">
                  <span class="font-medium">{{ c.nombre }}</span>
                  <button class="text-xs text-slate-500 underline" @click="alternarCategoria(c)">
                    {{ c.activo ? 'Desactivar' : 'Activar' }}
                  </button>
                </div>
                <ul class="mt-2 space-y-1">
                  <li
                    v-for="s in c.subcategorias"
                    :key="s.id"
                    class="flex items-center justify-between text-sm text-slate-600"
                    :class="{ 'opacity-50': !s.activo }"
                  >
                    <span>— {{ s.nombre }}</span>
                    <button class="text-xs text-slate-400 underline" @click="alternarSubcategoria(s)">
                      {{ s.activo ? 'Desactivar' : 'Activar' }}
                    </button>
                  </li>
                </ul>
              </li>
              <li v-if="!categoriasEgreso.length" class="text-sm text-slate-400">Sin categorías de egreso.</li>
            </ul>
          </div>
        </div>
      </section>
    </main>
  </div>
</template>
