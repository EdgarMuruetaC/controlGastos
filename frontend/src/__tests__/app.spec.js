import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import App from '../App.vue'

describe('Control de Gastos - Fase 1 (Menú, Catálogos y Tarjetas)', () => {
  let mockCategorias = []
  let mockCuentas = []

  beforeEach(() => {
    mockCategorias = [
      {
        id: 1,
        nombre: 'Vivienda',
        tipo: 'EGRESO',
        activo: true,
        subcategorias: [
          { id: 10, categoria_id: 1, nombre: 'Luz', activo: true }
        ]
      },
      {
        id: 2,
        nombre: 'Sueldo',
        tipo: 'INGRESO',
        activo: true,
        subcategorias: []
      }
    ]

    mockCuentas = [
      {
        id: 1,
        nombre: 'BBVA Nómina',
        tipo: 'DEBITO_EFECTIVO',
        saldo_inicial: 18500.0,
        limite_credito: null,
        dia_corte: null,
        dia_pago: null,
        activo: true
      },
      {
        id: 2,
        nombre: 'Visa Oro',
        tipo: 'CREDITO',
        saldo_inicial: 0,
        limite_credito: 45000.0,
        dia_corte: 15,
        dia_pago: 5,
        activo: true
      }
    ]

    global.fetch = vi.fn(async (url, options = {}) => {
      const method = options.method || 'GET'
      const body = options.body ? JSON.parse(options.body) : null

      if (url.endsWith('/categorias') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockCategorias }
      }
      if (url.endsWith('/categorias') && method === 'POST') {
        const created = { id: 3, ...body, subcategorias: [] }
        mockCategorias.push(created)
        return { ok: true, status: 201, json: async () => created }
      }
      if (url.endsWith('/subcategorias') && method === 'POST') {
        const created = { id: 11, ...body }
        const cat = mockCategorias.find((c) => c.id === body.categoria_id)
        if (cat) cat.subcategorias.push(created)
        return { ok: true, status: 201, json: async () => created }
      }
      if (url.endsWith('/cuentas-tarjetas') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockCuentas }
      }
      if (url.endsWith('/cuentas-tarjetas') && method === 'POST') {
        const created = { id: 3, ...body }
        mockCuentas.push(created)
        return { ok: true, status: 201, json: async () => created }
      }
      return { ok: true, status: 200, json: async () => ({}) }
    })
  })

  it('S2: renderiza el menú principal con las 4 secciones y resumen de tarjetas en Historial', async () => {
    const wrapper = mount(App)
    await flushPromises()

    expect(wrapper.text()).toContain('Flujo Anual')
    expect(wrapper.text()).toContain('Resumen Mensual')
    expect(wrapper.text()).toContain('Tarjetas y Cuentas')
    expect(wrapper.text()).toContain('Catálogos (ABC)')

    // En la pantalla principal se ve el resumen de cuentas/tarjetas
    expect(wrapper.text()).toContain('BBVA Nómina')
    expect(wrapper.text()).toContain('Visa Oro')
    expect(wrapper.text()).toContain('Corte: día 15')
  })

  it('S3: permite navegar a Catálogos (ABC) y crear categorías y subcategorías', async () => {
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.find('[data-testid="nav-catalogos"]').trigger('click')
    expect(wrapper.text()).toContain('Vivienda')
    expect(wrapper.text()).toContain('Luz')

    await wrapper.find('[data-testid="input-categoria-nombre"]').setValue('Transporte')
    await wrapper.find('[data-testid="select-categoria-tipo"]').setValue('EGRESO')
    await wrapper.find('[data-testid="form-categoria"]').trigger('submit.prevent')
    await flushPromises()

    expect(wrapper.text()).toContain('Transporte')
  })

  it('S4: permite navegar a Tarjetas y Cuentas y registrar una tarjeta de crédito con corte y pago', async () => {
    const wrapper = mount(App)
    await flushPromises()

    await wrapper.find('[data-testid="nav-tarjetas"]').trigger('click')
    expect(wrapper.text()).toContain('Visa Oro')

    await wrapper.find('[data-testid="select-cuenta-tipo"]').setValue('CREDITO')
    await wrapper.find('[data-testid="input-cuenta-nombre"]').setValue('Mastercard Azul')
    await wrapper.find('[data-testid="input-cuenta-limite"]').setValue('60000')
    await wrapper.find('[data-testid="input-cuenta-corte"]').setValue('20')
    await wrapper.find('[data-testid="input-cuenta-pago"]').setValue('10')
    await wrapper.find('[data-testid="form-cuenta"]').trigger('submit.prevent')
    await flushPromises()

    expect(wrapper.text()).toContain('Mastercard Azul')
    expect(wrapper.text()).toContain('Corte: día 20')
    expect(wrapper.text()).toContain('Pago: día 10')
  })
})
