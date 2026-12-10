import { useCallback, useEffect, useState } from 'react'
import { api, hora, dinero } from '../api.js'
import Reprogramar from './Reprogramar.jsx'

function MyBookings({ token }) {
  const [citas, setCitas] = useState([])
  const [reprogramando, setReprogramando] = useState(null)
  const [error, setError] = useState('')

  const cargar = useCallback(() => {
    api('/reservas/mis-reservas', { token })
      .then(setCitas)
      .catch((e) => setError(e.message))
  }, [token])

  useEffect(() => {
    cargar()
  }, [cargar])

  async function cancelar(id) {
    if (!window.confirm('¿Seguro que quieres cancelar esta cita?')) return
    setError('')
    try {
      await api(`/reservas/${id}/cancelar`, { method: 'PATCH', token })
      cargar()
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div className="card">
      <h2>Mis reservas</h2>
      {citas.length === 0 && <p>Aún no tienes reservas.</p>}
      <ul className="lista">
        {citas.map((c) => (
          <li key={c.id}>
            <div className="fila">
              <div className="info">
                <strong>{c.service_name}</strong>
                <span>
                  {c.appointment_date} · {hora(c.start_time)} · {c.hairdresser_name}
                </span>
                <span>
                  Total {dinero(c.total_price)} · {c.total_duration_minutes} min
                </span>
                <span className={`estado ${c.status}`}>{c.status}</span>
              </div>
              {c.status === 'CONFIRMED' && (
                <div className="botones">
                  <button onClick={() => setReprogramando(c.id)}>Reprogramar</button>
                  <button onClick={() => cancelar(c.id)}>Cancelar</button>
                </div>
              )}
            </div>
            {reprogramando === c.id && (
              <Reprogramar
                cita={c}
                token={token}
                onCerrar={() => setReprogramando(null)}
                onListo={() => {
                  setReprogramando(null)
                  cargar()
                }}
              />
            )}
          </li>
        ))}
      </ul>
      {error && <p className="error">{error}</p>}
    </div>
  )
}

export default MyBookings
