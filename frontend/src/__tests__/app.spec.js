import { describe, it, expect, beforeEach, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import App from '../App.vue'

describe('Control de Gastos - Fase 1 (Menú, Catálogos y Tarjetas)', () => {
  let mockCategorias = []
  let mockCuentas = []
  let mockMovimientos = []
  let mockResumen = null

  beforeEach(() => {
    mockMovimientos = []
    mockResumen = {
      deuda_total_tarjetas: '0.00',
      deuda_por_tarjeta: [],
      saldo_por_cuenta: [
        { cuenta_id: 1, nombre: 'BBVA Nómina', saldo: '18500.00' }
      ]
    }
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
      if (url.includes('/movimientos') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockMovimientos }
      }
      if (url.endsWith('/movimientos') && method === 'POST') {
        const created = { id: mockMovimientos.length + 1, ...body }
        mockMovimientos.push(created)
        return { ok: true, status: 201, json: async () => created }
      }
      if (url.endsWith('/resumen') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockResumen }
      }
      return { ok: true, status: 200, json: async () => ({}) }
    })
  })

  it('S2: renderiza el menú principal con las 4 secciones y el resumen en Movimientos', async () => {
    const wrapper = mount(App)
    await flushPromises()

    expect(wrapper.text()).toContain('Movimientos')
    expect(wrapper.text()).toContain('Resumen Mensual')
    expect(wrapper.text()).toContain('Tarjetas y Cuentas')
    expect(wrapper.text()).toContain('Catálogos (ABC)')

    // La pantalla inicial es Movimientos: muestra deuda de tarjetas y saldos
    expect(wrapper.text()).toContain('Deuda total tarjetas')
    expect(wrapper.text()).toContain('BBVA Nómina')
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

  it('S10: muestra los movimientos agrupados por fecha', async () => {
    mockMovimientos = [
      {
        id: 1,
        fecha: '2027-01-05',
        concepto: 'Mandado',
        tipo: 'GASTO',
        monto: '250.00',
        categoria_id: null,
        subcategoria_id: null,
        cuenta_id: 1,
        cuenta_destino_id: null,
        notas: null,
        saldo_resultante: '9750.00'
      },
      {
        id: 2,
        fecha: '2027-01-05',
        concepto: 'Sueldo',
        tipo: 'INGRESO',
        monto: '1000.00',
        categoria_id: null,
        subcategoria_id: null,
        cuenta_id: 1,
        cuenta_destino_id: null,
        notas: null,
        saldo_resultante: '10000.00'
      }
    ]
    const wrapper = mount(App)
    await flushPromises()

    expect(wrapper.text()).toContain('Mandado')
    expect(wrapper.text()).toContain('Sueldo')
    // Fecha formateada dd/mm/aaaa
    expect(wrapper.text()).toContain('05/01/2027')
    // Total del dia: 1000 - 250 = 750
    expect(wrapper.text()).toContain('750.00')
  })

  it('S14: cada movimiento muestra el saldo que dejo en su cuenta', async () => {
    mockMovimientos = [
      {
        id: 1,
        fecha: '2027-01-05',
        concepto: 'Mandado',
        tipo: 'GASTO',
        monto: '250.00',
        categoria_id: null,
        subcategoria_id: null,
        cuenta_id: 1,
        cuenta_destino_id: null,
        notas: null,
        saldo_resultante: '9750.00'
      }
    ]
    const wrapper = mount(App)
    await flushPromises()

    const saldos = wrapper.findAll('[data-testid="saldo-resultante"]')
    expect(saldos.length).toBe(1)
    expect(saldos[0].text()).toContain('9,750.00')
  })

  it('S11: el formulario pide cuenta destino para pago de tarjeta', async () => {
    const wrapper = mount(App)
    await flushPromises()

    expect(wrapper.find('[data-testid="select-mov-destino"]').exists()).toBe(false)

    await wrapper.find('[data-testid="select-mov-tipo"]').setValue('PAGO_TARJETA')
    await flushPromises()

    expect(wrapper.find('[data-testid="select-mov-destino"]').exists()).toBe(true)
    expect(wrapper.text()).toContain('Tarjeta a pagar')
  })

  it('S12: muestra el mensaje de saldo insuficiente y no agrega el movimiento', async () => {
    global.fetch = vi.fn(async (url, options = {}) => {
      const method = options.method || 'GET'
      if (url.includes('/movimientos') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockMovimientos }
      }
      if (url.endsWith('/movimientos') && method === 'POST') {
        return {
          ok: false,
          status: 422,
          json: async () => ({
            detail:
              'Saldo insuficiente en Bancoppel: disponible 500.00, el movimiento requiere 800.00.'
          })
        }
      }
      if (url.endsWith('/resumen') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockResumen }
      }
      if (url.endsWith('/categorias') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockCategorias }
      }
      if (url.endsWith('/cuentas-tarjetas') && method === 'GET') {
        return { ok: true, status: 200, json: async () => mockCuentas }
      }
      return { ok: true, status: 200, json: async () => ({}) }
    })

    const wrapper = mount(App)
    await flushPromises()

    await wrapper.find('[data-testid="input-mov-concepto"]').setValue('Compra grande')
    await wrapper.find('[data-testid="input-mov-monto"]').setValue('800')
    await wrapper.find('[data-testid="select-mov-cuenta"]').setValue('1')
    await wrapper.find('[data-testid="form-movimiento"]').trigger('submit.prevent')
    await flushPromises()

    expect(wrapper.text()).toContain('Saldo insuficiente en Bancoppel')
    // El movimiento NO se agrego a la lista
    expect(wrapper.text()).not.toContain('Compra grande')
  })
})
