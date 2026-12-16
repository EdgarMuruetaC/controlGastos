<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from './api.js'

const seccionActiva = ref('historial')

const secciones = [
  { id: 'historial', label: 'Flujo Anual', icono: '📈' },
  { id: 'mensual', label: 'Resumen Mensual', icono: '📊' },
  { id: 'tarjetas', label: 'Tarjetas y Cuentas', icono: '💳' },
  { id: 'catalogos', label: 'Catálogos (ABC)', icono: '🗂️' }
]

const categorias = ref([])
const cuentas = ref([])
const cargando = ref(false)
const error = ref('')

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
    const [cats, cuentasData] = await Promise.all([
      api.listarCategorias(),
      api.listarCuentasTarjetas()
    ])
    categorias.value = cats
    cuentas.value = cuentasData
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

      <!-- 1. Flujo Anual / Historial -->
      <section v-if="seccionActiva === 'historial'">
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
