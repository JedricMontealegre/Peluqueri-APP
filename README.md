# Peluqueri-APP

Peluqueri-APP es una solución de software monolítica por capas integrada con PostgreSQL, Redis y Docker, orientada al agendamiento inteligente de citas, catálogo de servicios y gestión eficiente de agendas para establecimientos de belleza y cuidado personal.

## Requisitos previos

* **Docker Desktop** (o Docker Engine con Docker Compose) activo en el sistema.
* **Git** para clonar el repositorio.

---

## Cómo arrancar el prototipo

1. **Clonar el repositorio y entrar a la carpeta del proyecto:**
   ```bash
   git clone [https://github.com/JedricMontealegre/Peluqueri-APP.git](https://github.com/JedricMontealegre/Peluqueri-APP.git)
   cd Peluqueri-APP
   ```

2. **Levantar todos los servicios con Docker Compose:**
   ```bash
   docker compose up --build
   ```
   > El sistema orquesta automáticamente 4 contenedores (`db`, `redis`, `backend` y `frontend`) mediante *healthchecks* cada 5 segundos. Al iniciar, el backend aplica las migraciones de Alembic en PostgreSQL y precarga datos de prueba (usuarios, servicios y horarios).

3. **Acceder a la aplicación en el navegador:**
   * **Interfaz Web (React):** http://localhost:3000
   * **Documentación interactiva API (Swagger UI):** http://localhost:8000/docs

---

## Credenciales de prueba precargadas

El sistema incluye datos iniciales (*seeders*) listos para probar cada rol de navegación:

| Rol | Correo electrónico | Contraseña | Funcionalidad principal |
| :--- | :--- | :--- | :--- |
| **Invitado** | *(No requiere cuenta)* | — | Agendar cita en 4 pasos con nombre y teléfono |
| **Cliente** | `user@system.com` | `User2026!` | Agendar citas y consultar historial (`Mis reservas`) |
| **Peluquero** | `carlos@peluqueriapp.com` | `Peluquero2026!` | Filtrar y consultar citas asignadas por fecha (`Mi agenda`) |
| **Administrador** | `admin@system.com` | `Admin2026!` | Crear/eliminar horarios por peluquero y cancelar citas (`Administración`). Gestionar el catálogo de servicios desde Swagger (`/admin/servicios`) |

---

## Comandos útiles

* **Detener los contenedores conservando los datos:**
  ```bash
  docker compose down
  ```
* **Reiniciar desde cero (borrando los volúmenes `postgres_data` y `uploads_data` y recargando los datos de prueba):**
  ```bash
  docker compose down -v
  docker compose up --build
  ```

---

## Migraciones de base de datos

El esquema se gestiona con Alembic (`backend/alembic/versions/`). El contenedor del backend ejecuta `alembic upgrade head` antes de iniciar la API, así que no hay que hacer nada manual. Para aplicar a mano:

```bash
docker compose exec backend alembic upgrade head
```

---

## Catálogo de servicios

Cada servicio tiene categoría (`CORTE`, `BARBA`, `COLOR`, `TRATAMIENTO`), imagen, precio y duración. Una cita admite como máximo un servicio por categoría; el precio y la duración se suman. El administrador gestiona el catálogo con estos endpoints (usar el botón *Authorize* de Swagger con el token del administrador):

| Método | Ruta | Uso |
| :--- | :--- | :--- |
| GET | `/api/v1/admin/servicios` | Lista todos los servicios, incluidos los inactivos |
| POST | `/api/v1/admin/servicios` | Crea un servicio |
| PATCH | `/api/v1/admin/servicios/{id}` | Edita datos parciales o desactiva (`is_active: false`) |
| POST | `/api/v1/admin/servicios/{id}/imagen` | Sube la imagen (JPG, PNG o WEBP, máximo 2 MB) |

Las imágenes se guardan en el volumen `uploads_data` y se sirven en `http://localhost:8000/uploads/...`.

---

## Sincronización con Google Calendar (opcional)

Si no se configura, la aplicación funciona igual y no se encola nada. Para activarla:

1. Crear en Google Cloud un proyecto, habilitar *Google Calendar API* y crear una cuenta de servicio con su llave JSON.
2. Guardar la llave en `secrets/google.json` en la raíz del proyecto (la carpeta `secrets/` no se sube a Git).
3. Compartir el calendario de la peluquería con el correo de la cuenta de servicio, con permiso para modificar eventos.
4. Arrancar indicando el calendario y la llave:
   ```bash
   GOOGLE_CALENDAR_ID=correo-del-calendario@gmail.com GOOGLE_CREDENTIALS_FILE=/secrets/google.json docker compose up --build
   ```

Cada cita creada, reprogramada o cancelada se registra en la tabla `calendar_sync_tasks` y un proceso en segundo plano la envía a Google con reintentos.

---

## Pruebas

```bash
docker compose exec backend pip install -r requirements-dev.txt
docker compose exec backend python -m pytest -q tests
```

---

## Estructura del repositorio

```text
Peluqueri-APP/
├── backend/              # API REST en FastAPI (Python 3.11) + SQLAlchemy + Alembic + Redis
├── frontend/             # Interfaz web en React 19 + Vite (Node 20)
├── docker-compose.yml    # Orquestación de contenedores, redes y volúmenes
└── README.md             # Guía de despliegue y uso del prototipo
```

---

## Equipo de desarrollo — Universidad Nacional de Colombia

* Jedric Julian Montealegre Contreras
* Camilo Andres Piñeros Ayala
* Daniel Mauricio Sanchez Tique
* Luis Eduardo Chaguezac
* Daniel Camilo Arias Martinez
