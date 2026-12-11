import { useEffect, useState } from 'react'
import { api, hora, hoy, dinero, CATEGORIAS } from '../api.js'
import Servicios from './Servicios.jsx'

function Booking({ token }) {
  const [paso, setPaso] = useState(1)
  const [servicios, setServicios] = useState([])
  const [peluqueros, setPeluqueros] = useState([])
  const [seleccion, setSeleccion] = useState({})
  const [peluquero, setPeluquero] = useState('')
  const [fecha, setFecha] = useState(hoy())
  const [franjas, setFranjas] = useState([])
  const [franja, setFranja] = useState(null)
  const [invitado, setInvitado] = useState({ nombre: '', telefono: '', correo: '' })
  const [cita, setCita] = useState(null)
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  useEffect(() => {
    api('/servicios').then(setServicios).catch((e) => setError(e.message))
    api('/peluqueros/disponibles')
      .then((lista) => {
        setPeluqueros(lista)
        if (lista.length) setPeluquero(String(lista[0].id))
      })
      .catch((e) => setError(e.message))
  }, [])

  const elegidos = CATEGORIAS.map(([codigo]) => seleccion[codigo]).filter(Boolean)
  const totalPrecio = elegidos.reduce((suma, s) => suma + s.price, 0)
  const totalMinutos = elegidos.reduce((suma, s) => suma + s.duration_minutes, 0)

  function elegirServicio(s) {
    setError('')
    setSeleccion((actual) => {
      const nueva = { ...actual }
      if (nueva[s.category] && nueva[s.category].id === s.id) delete nueva[s.category]
      else nueva[s.category] = s
      return nueva
    })
  }

  async function irAHoras() {
    setError('')
    setCargando(true)
    try {
      const ids = elegidos.map((s) => `servicio_ids=${s.id}`).join('&')
      const data = await api(`/disponibilidad?peluquero_id=${peluquero}&fecha=${fecha}&${ids}`)
      setFranjas(data.slots)
      setFranja(null)
      setPaso(3)
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  async function confirmar(evento) {
    evento.preventDefault()
    setError('')
    setCargando(true)
    try {
      const body = {
        hairdresser_id: Number(peluquero),
        service_ids: elegidos.map((s) => s.id),
        appointment_date: fecha,
        start_time: franja.start_time,
      }
      if (!token) {
        body.guest_name = invitado.nombre
        body.guest_phone = invitado.telefono
        body.guest_email = invitado.correo || null
      }
      const creada = await api('/reservas', { method: 'POST', body, token })
      setCita(creada)
    } catch (e) {
      setError(e.message)
    } finally {
      setCargando(false)
    }
  }

  function reiniciar() {
    setPaso(1)
    setSeleccion({})
    setFranja(null)
    setCita(null)
    setError('')
  }

  if (cita) {
    return (
      <div className="card">
        <h2>¡Cita confirmada!</h2>
        <ul className="resumen">
          {cita.services.map((s) => (
            <li key={s.service_id}>
              <span>{s.service_name}</span>
              <span>{dinero(s.price)}</span>
            </li>
          ))}
        </ul>
        <p>
          <strong>Total: {dinero(cita.total_price)}</strong> · {cita.total_duration_minutes} min
        </p>
        <p>
          Con {cita.hairdresser_name}, el {cita.appointment_date} a las {hora(cita.start_time)}
        </p>
        <p>Número de cita: {cita.id}</p>
        {!token && (
          <p className="nota">
            Guarda el número de cita y tu teléfono: los necesitas para cancelarla en la pestaña
            «Cancelar cita».
          </p>
        )}
        <button className="primary" onClick={reiniciar}>
          Agendar otra
        </button>
      </div>
    )
  }

  return (
    <div className="card">
      <p className="pasos">Paso {paso} de 4</p>

      {paso === 1 && (
        <>
          <h2>Elige tus servicios</h2>
          <p className="nota">Puedes elegir uno por categoría.</p>
          <Servicios servicios={servicios} seleccion={seleccion} onElegir={elegirServicio} />
          <div className="barra-total">
            <span>
              {elegidos.length === 0
                ? 'Aún no has elegido servicios'
                : `${elegidos.length} servicio(s) · ${totalMinutos} min · ${dinero(totalPrecio)}`}
            </span>
            <button className="primary" disabled={elegidos.length === 0} onClick={() => setPaso(2)}>
              Continuar
            </button>
          </div>
        </>
      )}

      {paso === 2 && (
        <>
          <h2>Elige fecha y peluquero</h2>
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
            Fecha
            <input
              type="date"
              min={hoy()}
              value={fecha}
              onChange={(e) => setFecha(e.target.value)}
            />
          </label>
          <div className="botones">
            <button onClick={() => setPaso(1)}>Atrás</button>
            <button
              className="primary"
              disabled={!peluquero || !fecha || cargando}
              onClick={irAHoras}
            >
              {cargando ? 'Buscando...' : 'Ver horarios'}
            </button>
          </div>
        </>
      )}

      {paso === 3 && (
        <>
          <h2>Elige una hora</h2>
          {franjas.length === 0 && <p>No hay horarios libres ese día.</p>}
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
            <button onClick={() => setPaso(2)}>Atrás</button>
            <button className="primary" disabled={!franja} onClick={() => setPaso(4)}>
              Siguiente
            </button>
          </div>
        </>
      )}

      {paso === 4 && (
        <form onSubmit={confirmar}>
          <h2>Confirma tu cita</h2>
          <ul className="resumen">
            {elegidos.map((s) => (
              <li key={s.id}>
                <span>{s.name}</span>
                <span>{dinero(s.price)}</span>
              </li>
            ))}
          </ul>
          <p>
            <strong>Total: {dinero(totalPrecio)}</strong> · {totalMinutos} min
          </p>
          <p>
            {fecha} · {hora(franja.start_time)}
          </p>

          {!token && (
            <>
              <label>
                Nombre
                <input
                  required
                  minLength={2}
                  value={invitado.nombre}
                  onChange={(e) => setInvitado({ ...invitado, nombre: e.target.value })}
                />
              </label>
              <label>
                Teléfono
                <input
                  type="tel"
                  required
                  minLength={6}
                  value={invitado.telefono}
                  onChange={(e) => setInvitado({ ...invitado, telefono: e.target.value })}
                />
              </label>
              <label>
                Correo (opcional)
                <input
                  type="email"
                  value={invitado.correo}
                  onChange={(e) => setInvitado({ ...invitado, correo: e.target.value })}
                />
              </label>
            </>
          )}

          <div className="botones">
            <button type="button" disabled={cargando} onClick={irAHoras}>
              Atrás
            </button>
            <button className="primary" disabled={cargando}>
              {cargando ? 'Reservando...' : 'Confirmar'}
            </button>
          </div>
        </form>
      )}

      {error && <p className="error">{error}</p>}
    </div>
  )
}

export default Booking
