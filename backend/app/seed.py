import os
import shutil
from datetime import time
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from app.core.config import settings
from app.models.domain import User, UserRole, Service, ServiceCategory, Schedule

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

SEED_IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "seed_images")


def _copiar_imagen(archivo: str):
    origen = os.path.join(SEED_IMAGES_DIR, archivo.replace("seed-", "", 1))
    if not os.path.isfile(origen):
        return None
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    shutil.copyfile(origen, os.path.join(settings.UPLOAD_DIR, archivo))
    return f"/uploads/{archivo}"


CATALOGO = [
    ("Balbo", "Barba con candado corto y perilla definida, perfilada a navaja", ServiceCategory.BARBA, 30, 25000, "seed-balbo.jpg"),
    ("Candado", "Barba alrededor de la boca unida al bigote, con mejillas limpias", ServiceCategory.BARBA, 25, 20000, "seed-candado.jpg"),
    ("Chevron", "Bigote ancho y tupido que cubre el labio superior, recortado y peinado", ServiceCategory.BARBA, 20, 18000, "seed-chevron.jpg"),
    ("Garibaldi", "Barba larga y voluminosa de punta redondeada, con lavado y modelado", ServiceCategory.BARBA, 35, 30000, "seed-garibaldi.jpg"),
    ("Lápiz", "Bigote fino y delineado a navaja, estilo clásico", ServiceCategory.BARBA, 20, 18000, "seed-lapiz.jpg"),
    ("Afeitado Total", "Afeitado completo con toalla caliente y crema hidratante", ServiceCategory.BARBA, 25, 22000, "seed-afeitado-total.jpg"),
    ("Buzz Cut", "Corte al ras con máquina, uniforme y de bajo mantenimiento", ServiceCategory.CORTE, 20, 20000, "seed-buzz-cut.jpg"),
    ("Capas con Flequillo", "Cabello largo en capas con flequillo, lavado y secado incluidos", ServiceCategory.CORTE, 60, 55000, "seed-capas-con-flequillo.jpg"),
    ("Curly Bob", "Bob rizado cortado en seco para definir y dar volumen a los rizos", ServiceCategory.CORTE, 60, 60000, "seed-curly-bob.jpg"),
    ("French Bob", "Bob a la altura de la mandíbula con flequillo recto, estilo francés", ServiceCategory.CORTE, 50, 55000, "seed-french-bob.jpg"),
    ("Low Fade", "Degradado bajo en laterales y nuca, con parte superior a tijera", ServiceCategory.CORTE, 40, 30000, "seed-low-fade.jpg"),
    ("Mullet", "Corte corto adelante y laterales, largo atrás, con textura", ServiceCategory.CORTE, 45, 40000, "seed-mullet.jpg"),
    ("Pixie", "Corte corto y ligero con capas superiores y nuca limpia", ServiceCategory.CORTE, 40, 40000, "seed-pixie.jpg"),
    ("Corte Siete", "Degradado con línea rasurada en forma de siete, con diseño a navaja", ServiceCategory.CORTE, 45, 35000, "seed-siete.jpg"),
    ("Balayage", "Aclarado degradado pintado a mano para un efecto natural de luz", ServiceCategory.COLOR, 180, 220000, "seed-balayage.jpg"),
    ("Ghost Roots", "Raíz oscura difuminada con mechones de color intenso en las puntas", ServiceCategory.COLOR, 150, 160000, "seed-ghost-roots.jpg"),
    ("Money Piece", "Mechones frontales aclarados que enmarcan el rostro", ServiceCategory.COLOR, 120, 130000, "seed-money-piece.jpg"),
    ("Peek-a-boo", "Color vivo oculto bajo la capa superior, visible al mover el cabello", ServiceCategory.COLOR, 120, 140000, "seed-peek-a-boo.jpg"),
    ("Split Dye", "Cabello dividido por la mitad en dos colores contrastantes", ServiceCategory.COLOR, 150, 180000, "seed-split-dye.jpg"),
    ("Tinte Global", "Coloración completa de raíz a puntas con tratamiento de brillo", ServiceCategory.COLOR, 120, 110000, "seed-tinte-global.jpg"),
    ("Botox Capilar", "Relleno de fibra capilar que reduce el frizz y devuelve el brillo", ServiceCategory.TRATAMIENTO, 90, 120000, "seed-botox-capilar.jpg"),
    ("Hidratación Profunda", "Mascarilla nutritiva para cabello seco o maltratado", ServiceCategory.TRATAMIENTO, 60, 60000, "seed-hidratacion-profunda.jpg"),
    ("Keratina", "Alisado con keratina para un cabello liso, suave y sin frizz", ServiceCategory.TRATAMIENTO, 150, 180000, "seed-keratina.jpg"),
]


def run_seeders(db: Session):
    # 1. Evitar duplicados si ya se ejecutó
    if db.query(User).first():
        return

    # 2. Usuarios de prueba (Requeridos en Sección 6 + Peluqueros)
    users = [
        User(
            full_name="Administrador Salón",
            email="admin@system.com",
            phone="3000000001",
            hashed_password=pwd_context.hash("Admin2026!"),
            role=UserRole.ADMIN
        ),
        User(
            full_name="Cliente Prueba",
            email="user@system.com",
            phone="3000000002",
            hashed_password=pwd_context.hash("User2026!"),
            role=UserRole.CLIENT
        ),
        User(
            full_name="Carlos Estilista",
            email="carlos@peluqueriapp.com",
            phone="3000000003",
            hashed_password=pwd_context.hash("Peluquero2026!"),
            role=UserRole.HAIRDRESSER
        ),
        User(
            full_name="Laura Colorista",
            email="laura@peluqueriapp.com",
            phone="3000000004",
            hashed_password=pwd_context.hash("Peluquero2026!"),
            role=UserRole.HAIRDRESSER
        ),
    ]
    db.add_all(users)
    db.commit()

    # 3. Catálogo de Servicios (FR-03)
    services = [
        Service(
            name=nombre,
            description=descripcion,
            category=categoria,
            duration_minutes=minutos,
            price=precio,
            image_url=_copiar_imagen(archivo),
        )
        for nombre, descripcion, categoria, minutos, precio, archivo in CATALOGO
    ]
    db.add_all(services)
    db.commit()

    # 4. Horarios base para los peluqueros (Lunes a Sábado: 08:00 - 18:00)
    hairdressers = db.query(User).filter(User.role == UserRole.HAIRDRESSER).all()
    schedules = []
    for hd in hairdressers:
        for day in range(0, 6): # 0=Lunes a 5=Sábado
            schedules.append(
                Schedule(
                    hairdresser_id=hd.id,
                    day_of_week=day,
                    start_time=time(8, 0),
                    end_time=time(18, 0),
                    is_available=True
                )
            )
    db.add_all(schedules)
    db.commit()