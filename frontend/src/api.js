const API_BASE = import.meta.env?.VITE_API_URL || 'http://localhost:8000/api'

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options.headers || {})
    },
    ...options
  })

  if (!response.ok) {
    let detail = 'Error en la comunicación con el servidor.'
    try {
      const data = await response.json()
      if (typeof data.detail === 'string') {
        detail = data.detail
      } else if (Array.isArray(data.detail)) {
        detail = data.detail.map((err) => err.msg).join(' | ')
      }
    } catch {
      // ignore json parse errors
    }
    throw new Error(detail)
  }

  if (response.status === 204) {
    return null
  }
  return response.json()
}

export const api = {
  // Categorías
  listarCategorias: () => request('/categorias'),
  crearCategoria: (payload) =>
    request('/categorias', { method: 'POST', body: JSON.stringify(payload) }),
  actualizarCategoria: (id, payload) =>
    request(`/categorias/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  eliminarCategoria: (id) =>
    request(`/categorias/${id}`, { method: 'DELETE' }),

  // Subcategorías
  crearSubcategoria: (payload) =>
    request('/subcategorias', { method: 'POST', body: JSON.stringify(payload) }),
  actualizarSubcategoria: (id, payload) =>
    request(`/subcategorias/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  eliminarSubcategoria: (id) =>
    request(`/subcategorias/${id}`, { method: 'DELETE' }),

  // Cuentas y Tarjetas
  listarCuentasTarjetas: () => request('/cuentas-tarjetas'),
  crearCuentaTarjeta: (payload) =>
    request('/cuentas-tarjetas', { method: 'POST', body: JSON.stringify(payload) }),
  actualizarCuentaTarjeta: (id, payload) =>
    request(`/cuentas-tarjetas/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  eliminarCuentaTarjeta: (id) =>
    request(`/cuentas-tarjetas/${id}`, { method: 'DELETE' }),

  // Movimientos
  listarMovimientos: (filtros = {}) => {
    const params = new URLSearchParams()
    Object.entries(filtros).forEach(([clave, valor]) => {
      if (valor !== undefined && valor !== null && valor !== '') {
        params.append(clave, valor)
      }
    })
    const query = params.toString()
    return request(`/movimientos${query ? `?${query}` : ''}`)
  },
  crearMovimiento: (payload) =>
    request('/movimientos', { method: 'POST', body: JSON.stringify(payload) }),
  actualizarMovimiento: (id, payload) =>
    request(`/movimientos/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  eliminarMovimiento: (id) =>
    request(`/movimientos/${id}`, { method: 'DELETE' }),

  // Resumen
  obtenerResumen: () => request('/resumen')
}
