from datetime import date, time
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, model_validator
from app.models.domain import UserRole, AppointmentStatus, ServiceCategory


# =========================================================
# DTOs DE AUTENTICACIÓN Y USUARIOS (FR-01 / NFR-04)
# =========================================================

class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=120)
    phone: Optional[str] = Field(None, max_length=20)
    password: str = Field(..., min_length=6, max_length=72)


class UserLoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    phone: Optional[str]
    role: UserRole
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# =========================================================
# DTOs DE AGENDA DEL PELUQUERO (FR-05 / US-02)
# =========================================================

class HairdresserAppointmentResponse(BaseModel):
    id: int
    appointment_date: date
    start_time: time
    end_time: time
    status: AppointmentStatus
    service_name: str
    duration_minutes: int
    client_name: str
    client_phone: Optional[str]
    is_guest: bool


# =========================================================
# DTOs DE GESTIÓN DE HORARIOS ADMIN (FR-06)
# =========================================================

class ScheduleCreateRequest(BaseModel):
    hairdresser_id: int
    day_of_week: int = Field(..., ge=0, le=6, description="0=Lunes ... 6=Domingo")
    start_time: time
    end_time: time
    is_available: bool = True


class ScheduleUpdateRequest(BaseModel):
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    is_available: Optional[bool] = None


class ScheduleResponse(BaseModel):
    id: int
    hairdresser_id: int
    hairdresser_name: str
    day_of_week: int
    start_time: time
    end_time: time
    is_available: bool


# =========================================================
# DTOs DE CATÁLOGO, DISPONIBILIDAD Y RESERVAS (FR-02, FR-03, FR-04, FR-08)
# =========================================================

class ServiceResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    category: ServiceCategory
    image_url: Optional[str]
    duration_minutes: int
    price: float
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ServiceCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=80)
    description: Optional[str] = Field(None, max_length=255)
    category: ServiceCategory
    price: float = Field(..., gt=0)
    duration_minutes: int = Field(..., ge=5, le=480)


class ServiceUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=80)
    description: Optional[str] = Field(None, max_length=255)
    category: Optional[ServiceCategory] = None
    price: Optional[float] = Field(None, gt=0)
    duration_minutes: Optional[int] = Field(None, ge=5, le=480)
    is_active: Optional[bool] = None


class HairdresserPublicResponse(BaseModel):
    id: int
    full_name: str

    model_config = ConfigDict(from_attributes=True)


class TimeSlotResponse(BaseModel):
    start_time: time
    end_time: time
    available: bool = True


class AvailabilityResponse(BaseModel):
    hairdresser_id: int
    hairdresser_name: str
    date: date
    service_id: Optional[int] = None
    service_ids: list[int] = []
    duration_minutes: int
    slots: list[TimeSlotResponse]
    cached: bool = False


class AppointmentCreateRequest(BaseModel):
    hairdresser_id: int
    service_ids: Optional[list[int]] = None
    service_id: Optional[int] = None
    appointment_date: date
    start_time: time
    guest_name: Optional[str] = Field(None, min_length=2, max_length=100)
    guest_phone: Optional[str] = Field(None, min_length=6, max_length=20)
    guest_email: Optional[str] = Field(None, max_length=120)

    @model_validator(mode="after")
    def unify_services(self):
        if not self.service_ids and self.service_id is not None:
            self.service_ids = [self.service_id]
        if not self.service_ids:
            raise ValueError("Debes elegir al menos un servicio")
        return self


class AppointmentRescheduleRequest(BaseModel):
    hairdresser_id: Optional[int] = None
    appointment_date: date
    start_time: time
    guest_phone: Optional[str] = None


class AppointmentCancelRequest(BaseModel):
    guest_phone: Optional[str] = None


class AppointmentItemResponse(BaseModel):
    service_id: int
    category: ServiceCategory
    service_name: str
    price: float
    duration_minutes: int


class AppointmentResponse(BaseModel):
    id: int
    hairdresser_id: int
    hairdresser_name: str
    service_id: int
    service_name: str
    service_price: float
    duration_minutes: int
    services: list[AppointmentItemResponse] = []
    total_price: float = 0
    total_duration_minutes: int = 0
    client_id: Optional[int]
    client_name: str
    client_phone: Optional[str]
    guest_email: Optional[str]
    appointment_date: date
    start_time: time
    end_time: time
    status: AppointmentStatus