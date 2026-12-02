import enum
from sqlalchemy import (
    Column, Integer, String, Float, Date, Time, DateTime, Text, Index,
    ForeignKey, Enum, UniqueConstraint, Boolean, text
)
from sqlalchemy.orm import relationship, declarative_base

# Declaración obligatoria de Base para que FastAPI/SQLAlchemy reconozca los modelos
Base = declarative_base()

class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    HAIRDRESSER = "HAIRDRESSER"
    CLIENT = "CLIENT"

class AppointmentStatus(str, enum.Enum):
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"

class ServiceCategory(str, enum.Enum):
    CORTE = "CORTE"
    BARBA = "BARBA"
    COLOR = "COLOR"
    TRATAMIENTO = "TRATAMIENTO"

CATEGORY_ORDER = list(ServiceCategory)

class CalendarAction(str, enum.Enum):
    CREATE = "CREATE"
    UPDATE = "UPDATE"
    DELETE = "DELETE"

class CalendarTaskStatus(str, enum.Enum):
    PENDING = "PENDING"
    DONE = "DONE"
    FAILED = "FAILED"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(100), nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    phone = Column(String(20), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.CLIENT, nullable=False)
    is_active = Column(Boolean, default=True)

    schedules = relationship("Schedule", back_populates="hairdresser")
    hairdresser_appointments = relationship(
        "Appointment", foreign_keys="Appointment.hairdresser_id", back_populates="hairdresser"
    )

class Service(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    description = Column(String(255), nullable=True)
    category = Column(Enum(ServiceCategory, native_enum=False, length=20), nullable=False)
    image_url = Column(String(255), nullable=True)
    duration_minutes = Column(Integer, nullable=False, default=30)
    price = Column(Float, nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, server_default=text("true"))

class Schedule(Base):
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    hairdresser_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    day_of_week = Column(Integer, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    is_available = Column(Boolean, default=True)

    hairdresser = relationship("User", back_populates="schedules")

class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    hairdresser_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)

    client_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    guest_name = Column(String(100), nullable=True)
    guest_phone = Column(String(20), nullable=True)
    guest_email = Column(String(120), nullable=True)

    appointment_date = Column(Date, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    status = Column(Enum(AppointmentStatus), default=AppointmentStatus.CONFIRMED, nullable=False)
    total_price = Column(Float, nullable=False, default=0, server_default=text("0"))
    total_duration_minutes = Column(Integer, nullable=False, default=0, server_default=text("0"))
    google_event_id = Column(String(255), nullable=True)

    hairdresser = relationship("User", foreign_keys=[hairdresser_id], back_populates="hairdresser_appointments")
    service = relationship("Service")
    items = relationship(
        "AppointmentService", back_populates="appointment", cascade="all, delete-orphan"
    )

    __table_args__ = (
        UniqueConstraint("hairdresser_id", "appointment_date", "start_time", name="uq_hairdresser_slot"),
    )


class AppointmentService(Base):
    __tablename__ = "appointment_services"

    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False)
    service_id = Column(Integer, ForeignKey("services.id"), nullable=False)
    category = Column(Enum(ServiceCategory, native_enum=False, length=20), nullable=False)
    service_name = Column(String(80), nullable=False)
    price = Column(Float, nullable=False)
    duration_minutes = Column(Integer, nullable=False)

    appointment = relationship("Appointment", back_populates="items")

    __table_args__ = (
        UniqueConstraint("appointment_id", "category", name="uq_appointment_category"),
    )


class CalendarSyncTask(Base):
    __tablename__ = "calendar_sync_tasks"

    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id", ondelete="CASCADE"), nullable=False)
    action = Column(Enum(CalendarAction, native_enum=False, length=20), nullable=False)
    status = Column(
        Enum(CalendarTaskStatus, native_enum=False, length=20),
        nullable=False,
        default=CalendarTaskStatus.PENDING,
    )
    attempts = Column(Integer, nullable=False, default=0, server_default=text("0"))
    next_attempt_at = Column(DateTime, nullable=False, server_default=text("now()"))
    last_error = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=text("now()"))
    processed_at = Column(DateTime, nullable=True)

    __table_args__ = (
        Index("ix_calendar_tasks_pending", "status", "next_attempt_at"),
    )
