import { useCallback, useEffect, useState } from 'react'
import { api, dinero, CATEGORIAS } from '../api.js'
import { Miniatura } from './Servicios.jsx'

const VACIO = { name: '', description: '', category: 'CORTE', price: '', duration_minutes: '' }
const MAXIMO_BYTES = 2 * 1024 * 1024

function AdminServicios({ token }) {
  const [servicios, setServicios] = useState([])
  const [form, setForm] = useState(VACIO)
  const [editando, setEditando] = useState(null)
  const [imagen, setImagen] = useState(null)
  const [claveArchivo, setClaveArchivo] = useState(0)
  const [mensaje, setMensaje] = useState('')
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  const cargar = useCallback(() => {
    api('/admin/servicios', { token })
      .then(setServicios)
      .catch((e) => setError(e.message))
  }, [token])

  useEffect(() => {
    cargar()
  }, [cargar])

  function cambiar(campo, valor) {
    setForm({ ...form, [campo]: valor })
  }

  function limpiar() {
    setForm(VACIO)
    setEditando(null)
    setImagen(null)
    setClaveArchivo((n) => n + 1)
  }

  function editar(s) {
    setEditando(s.id)
    setForm({
      name: s.name,
      description: s.description || '',
      category: s.category,
      price: String(s.price),
      duration_minutes: String(s.duration_minutes),
    })
    setImagen(null)
    setClaveArchivo((n) => n + 1)
    setError('')
    setMensaje('')
  }

  function elegirImagen(evento) {
    const archivo = evento.target.files[0] || null
    if (archivo && archivo.size > MAXIMO_BYTES) {
      setError('La imagen supera los 2 MB')
      evento.target.value = ''
      setImagen(null)
      return
    }
    setError('')
    setImagen(archivo)
  }

  async function guardar(evento) {
    evento.preventDefault()
    setError('')
    setMensaje('')
    setCargando(true)
    try {
      const datos = {
        name: form.name,
        description: form.description || null,
        category: form.category,
        price: Number(form.price),
        duration_minutes: Number(form.duration_minutes),
      }
      const guardado = editando
        ? await api(`/admin/servicios/${editando}`, { method: 'PATCH', token, body: datos })
        : await api('/admin/servicios', { method: 'POST', token, body: datos })

      if (imagen) {
        const archivo = new FormData()
        archivo.append('file', imagen)
        try {
          await api(`/admin/servicios/${guardado.id}/imagen`, {
            method: 'POST',
            token,
            body: archivo,
          })
        } catch (e) {
          setEditando(guardado.id)
          cargar()
          setError(`El servicio se guardó, pero la imagen falló: ${e.message}`)
          return
        }
      }

      setMensaje(editando ? 'Servicio actualizado' : 'Servicio creado')
      limpiar()
      cargar()
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  async function cambiarActivo(s) {
    setError('')
    setMensaje('')
    try {
      await api(`/admin/servicios/${s.id}`, {
        method: 'PATCH',
        token,
        body: { is_active: !s.is_active },
      })
      setMensaje(s.is_active ? 'Servicio desactivado' : 'Servicio activado')
      cargar()
    } catch (e) {
      setError(e.message)
    }
  }

  const etiquetas = Object.fromEntries(CATEGORIAS)

  return (
    <>
      <div className="card">
        <h2>Catálogo de servicios</h2>
        {servicios.length === 0 && <p className="vacio">Aún no hay servicios.</p>}
        <ul className="lista">
          {servicios.map((s) => (
            <li key={s.id} className="fila">
              <Miniatura servicio={s} />
              <div className="info">
                <strong>{s.name}</strong>
                <span>
                  {etiquetas[s.category]} · {s.duration_minutes} min · {dinero(s.price)}
                </span>
                {!s.is_active && <span className="estado CANCELLED">Desactivado</span>}
              </div>
              <div className="botones">
                <button onClick={() => editar(s)}>Editar</button>
                <button onClick={() => cambiarActivo(s)}>
                  {s.is_active ? 'Desactivar' : 'Activar'}
                </button>
              </div>
            </li>
          ))}
        </ul>
      </div>

      <form className="card" onSubmit={guardar}>
        <h2>{editando ? 'Editar servicio' : 'Nuevo servicio'}</h2>
        <label>
          Nombre
          <input
            required
            minLength={2}
            maxLength={80}
            value={form.name}
            onChange={(e) => cambiar('name', e.target.value)}
          />
        </label>
        <label>
          Descripción (opcional)
          <input
            maxLength={255}
            value={form.description}
            onChange={(e) => cambiar('description', e.target.value)}
          />
        </label>
        <label>
          Categoría
          <select value={form.category} onChange={(e) => cambiar('category', e.target.value)}>
            {CATEGORIAS.map(([codigo, etiqueta]) => (
              <option key={codigo} value={codigo}>
                {etiqueta}
              </option>
            ))}
          </select>
        </label>
        <label>
          Precio
          <input
            type="number"
            required
            min="1"
            step="any"
            value={form.price}
            onChange={(e) => cambiar('price', e.target.value)}
          />
        </label>
        <label>
          Duración (minutos)
          <input
            type="number"
            required
            min="5"
            max="480"
            value={form.duration_minutes}
            onChange={(e) => cambiar('duration_minutes', e.target.value)}
          />
        </label>
        <label>
          Imagen (JPG, PNG o WEBP, máximo 2 MB)
          <input
            key={claveArchivo}
            type="file"
            accept="image/jpeg,image/png,image/webp"
            onChange={elegirImagen}
          />
        </label>
        <div className="botones">
          {editando && (
            <button type="button" onClick={limpiar}>
              Cancelar edición
            </button>
          )}
          <button className="primary" disabled={cargando}>
            {cargando ? 'Guardando...' : editando ? 'Guardar cambios' : 'Crear servicio'}
          </button>
        </div>
      </form>

      {mensaje && <p className="ok">{mensaje}</p>}
      {error && <p className="error">{error}</p>}
    </>
  )
}

export default AdminServicios
