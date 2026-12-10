import { useEffect, useState } from 'react'
import { api, hora, hoy } from '../api.js'

function Reprogramar({ cita, token, onListo, onCerrar }) {
  const [peluqueros, setPeluqueros] = useState([])
  const [peluquero, setPeluquero] = useState(String(cita.hairdresser_id))
  const [fecha, setFecha] = useState(hoy())
  const [franjas, setFranjas] = useState([])
  const [franja, setFranja] = useState(null)
  const [buscado, setBuscado] = useState(false)
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  useEffect(() => {
    api('/peluqueros/disponibles')
      .then(setPeluqueros)
      .catch((e) => setError(e.message))
  }, [])

  async function verHorarios() {
    setError('')
    setCargando(true)
    try {
      const ids = cita.services.map((s) => `servicio_ids=${s.service_id}`).join('&')
      const data = await api(`/disponibilidad?peluquero_id=${peluquero}&fecha=${fecha}&${ids}`)
      setFranjas(data.slots)
      setFranja(null)
      setBuscado(true)
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  async function confirmar() {
    setError('')
    setCargando(true)
    try {
      await api(`/reservas/${cita.id}/reprogramar`, {
        method: 'PUT',
        token,
        body: {
          hairdresser_id: Number(peluquero),
          appointment_date: fecha,
          start_time: franja.start_time,
        },
      })
      onListo()
    } catch (e) {
      setError(e.message)
      setCargando(false)
    }
  }

  return (
    <div className="subformulario">
      <h3>Reprogramar cita {cita.id}</h3>
      <label>
        Peluquero
        <select value={peluquero} onChange={(e) => setPeluquero(e.target.value)}>
          {peluqueros.map((p) => (
            <option key={p.id} value={p.id}>
              {p.full_name}
            </option>
          ))}
        </select>
      </label>
      <label>
        Nueva fecha
        <input type="date" min={hoy()} value={fecha} onChange={(e) => setFecha(e.target.value)} />
      </label>
      <button disabled={!peluquero || !fecha || cargando} onClick={verHorarios}>
        {cargando ? 'Buscando...' : 'Ver horarios'}
      </button>

      {buscado && franjas.length === 0 && <p>No hay horarios libres ese día.</p>}
      <div className="franjas">
        {franjas.map((f) => (
          <button
            key={f.start_time}
            className={franja && franja.start_time === f.start_time ? 'franja activa' : 'franja'}
            onClick={() => setFranja(f)}
          >
            {hora(f.start_time)}
          </button>
        ))}
      </div>

      <div className="botones">
        <button onClick={onCerrar}>Cerrar</button>
        <button className="primary" disabled={!franja || cargando} onClick={confirmar}>
          Confirmar cambio
        </button>
      </div>
      {error && <p className="error">{error}</p>}
    </div>
  )
}

export default Reprogramar
