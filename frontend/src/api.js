const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api/v1'
const API_ORIGIN = API_URL.replace(/\/api\/v1\/?$/, '')

export async function api(path, { method = 'GET', body, token } = {}) {
  const headers = {}
  const esArchivo = body instanceof FormData
  if (body && !esArchivo) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`

  const response = await fetch(`${API_URL}${path}`, {
    method,
    headers,
    body: body ? (esArchivo ? body : JSON.stringify(body)) : undefined,
  })

  if (response.status === 204) return null

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    const detail = data && data.detail
    throw new Error(
      typeof detail === 'string' ? detail : 'Datos inválidos, revisa el formulario',
    )
  }

  return data
}

export function hora(texto) {
  return texto.slice(0, 5)
}

export const DIAS = ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo']

export const CATEGORIAS = [
  ['CORTE', 'Corte'],
  ['BARBA', 'Barba'],
  ['COLOR', 'Color'],
  ['TRATAMIENTO', 'Tratamiento'],
]

export function dinero(valor) {
  return `$${Number(valor).toLocaleString('es-CO')}`
}

export function urlImagen(ruta) {
  if (!ruta) return null
  return ruta.startsWith('http') ? ruta : `${API_ORIGIN}${ruta}`
}

export function hoy() {
  const d = new Date()
  const mes = String(d.getMonth() + 1).padStart(2, '0')
  const dia = String(d.getDate()).padStart(2, '0')
  return `${d.getFullYear()}-${mes}-${dia}`
}
