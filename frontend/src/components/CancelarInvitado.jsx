import { useState } from 'react'
import { api } from '../api.js'

function CancelarInvitado() {
  const [numero, setNumero] = useState('')
  const [telefono, setTelefono] = useState('')
  const [mensaje, setMensaje] = useState('')
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  async function cancelar(evento) {
    evento.preventDefault()
    if (!window.confirm('¿Seguro que quieres cancelar esta cita?')) return
    setError('')
    setMensaje('')
    setCargando(true)
    try {
      await api(`/reservas/${numero}/cancelar`, {
        method: 'PATCH',
        body: { guest_phone: telefono },
      })
      setMensaje(`La cita ${numero} fue cancelada.`)
      setNumero('')
      setTelefono('')
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  return (
    <form className="card" onSubmit={cancelar}>
      <h2>Cancelar una cita</h2>
      <p className="nota">
        Escribe el número de cita que recibiste al reservar y el teléfono con el que reservaste.
      </p>
      <label>
        Número de cita
        <input
          type="number"
          min="1"
          required
          value={numero}
          onChange={(e) => setNumero(e.target.value)}
        />
      </label>
      <label>
        Teléfono
        <input
          type="tel"
          required
          minLength={6}
          value={telefono}
          onChange={(e) => setTelefono(e.target.value)}
        />
      </label>
      <button className="primary" disabled={cargando}>
        {cargando ? 'Cancelando...' : 'Cancelar cita'}
      </button>
      {mensaje && <p className="ok">{mensaje}</p>}
      {error && <p className="error">{error}</p>}
    </form>
  )
}

export default CancelarInvitado
