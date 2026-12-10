import { CATEGORIAS, dinero, urlImagen } from '../api.js'

export function Miniatura({ servicio }) {
  const url = urlImagen(servicio.image_url)
  if (url) return <img className="miniatura" src={url} alt={servicio.name} />
  return <div className="miniatura vacia">{servicio.name.charAt(0)}</div>
}

function Servicios({ servicios, seleccion, onElegir }) {
  return (
    <>
      {CATEGORIAS.map(([codigo, etiqueta]) => {
        const grupo = servicios.filter((s) => s.category === codigo)
        if (grupo.length === 0) return null
        return (
          <section key={codigo} className="categoria">
            <h3>{etiqueta}</h3>
            <ul className="lista">
              {grupo.map((s) => {
                const activo = Boolean(seleccion[codigo] && seleccion[codigo].id === s.id)
                return (
                  <li key={s.id}>
                    <button
                      type="button"
                      className={activo ? 'tarjeta activa' : 'tarjeta'}
                      aria-pressed={activo}
                      onClick={() => onElegir(s)}
                    >
                      <Miniatura servicio={s} />
                      <span className="tarjeta-texto">
                        <strong>{s.name}</strong>
                        {s.description && <small>{s.description}</small>}
                        <span>
                          {s.duration_minutes} min · {dinero(s.price)}
                        </span>
                      </span>
                    </button>
                  </li>
                )
              })}
            </ul>
          </section>
        )
      })}
    </>
  )
}

export default Servicios
