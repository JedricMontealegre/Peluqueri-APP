import json
from datetime import date, datetime
from zoneinfo import ZoneInfo
from typing import List, Optional
import redis
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.domain import (
    User, UserRole, Appointment, AppointmentStatus, AppointmentService, CATEGORY_ORDER,
    CalendarAction,
)
from app.rules import (
    SelectionError, add_minutes, overlaps, validate_selection,
    total_price, total_minutes, free_slots, is_past,
)
from app.repositories.base_repo import (
    UserRepository,
    ServiceRepository,
    AppointmentRepository,
    CalendarTaskRepository,
)
from app.schemas.dtos import (
    TimeSlotResponse,
    AvailabilityResponse,
    AppointmentCreateRequest,
    AppointmentRescheduleRequest,
    AppointmentResponse,
    AppointmentItemResponse,
)


class BookingService:
    """Componentes ServicioDisponibilidad y ServicioReservas (FR-02, FR-04, FR-08, NFR-01, NFR-03)."""

    SLOT_STEP_MINUTES = 30
    CACHE_TTL_SECONDS = 300  # 5 minutos

    def __init__(self, db: Session):
        self.db = db
        self.user_repo = UserRepository(db)
        self.service_repo = ServiceRepository(db)
        self.appt_repo = AppointmentRepository(db)
        self.calendar_repo = CalendarTaskRepository(db)
        self.redis = self._init_redis()

    def _init_redis(self) -> Optional[redis.Redis]:
        try:
            client = redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_timeout=1,
                socket_connect_timeout=1,
            )
            client.ping()
            return client
        except Exception:
            return None

    def _cache_key(
        self, hairdresser_id: int, target_date: date, service_ids: List[int]
    ) -> str:
        ids = "-".join(str(i) for i in sorted(service_ids)) or "0"
        return f"availability:{hairdresser_id}:{target_date.isoformat()}:{ids}"

    def _invalidate_availability_cache(
        self, hairdresser_id: int, target_date: date
    ) -> None:
        if not self.redis:
            return
        try:
            pattern = f"availability:{hairdresser_id}:{target_date.isoformat()}:*"
            keys = list(self.redis.scan_iter(match=pattern))
            if keys:
                self.redis.delete(*keys)
        except Exception:
            pass

    @staticmethod
    def _now() -> datetime:
        return datetime.now(ZoneInfo(settings.TIMEZONE)).replace(tzinfo=None)

    def _without_past_slots(
        self, response: AvailabilityResponse
    ) -> AvailabilityResponse:
        now = self._now()
        response.slots = [
            slot for slot in response.slots
            if not is_past(response.date, slot.start_time, now)
        ]
        return response

    def _enqueue_calendar(self, appointment_id: int, action: CalendarAction) -> None:
        if settings.calendar_enabled:
            self.calendar_repo.enqueue(appointment_id, action)

    _add_minutes = staticmethod(add_minutes)
    _overlaps = staticmethod(overlaps)

    def _load_selection(self, service_ids: List[int]):
        unique_ids = list(dict.fromkeys(service_ids))
        found = self.service_repo.list_by_ids(unique_ids)
        if len(found) != len(unique_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Servicio no encontrado",
            )
        inactive = [s.name for s in found if not s.is_active]
        if inactive:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El servicio {inactive[0]} ya no está disponible",
            )
        try:
            validate_selection([s.category for s in found])
        except SelectionError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)
            )
        return sorted(found, key=lambda s: CATEGORY_ORDER.index(s.category))

    # =========================================================
    # MOTOR DE DISPONIBILIDAD CON CACHÉ REDIS (FR-04 / NFR-01)
    # =========================================================

    def get_available_slots(
        self,
        hairdresser_id: int,
        target_date: date,
        service_ids: Optional[List[int]] = None,
    ) -> AvailabilityResponse:
        hairdresser = self.user_repo.get_by_id(hairdresser_id)
        if not hairdresser or hairdresser.role != UserRole.HAIRDRESSER:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Peluquero no encontrado",
            )

        service_ids = list(service_ids or [])
        duration = self.SLOT_STEP_MINUTES
        if service_ids:
            selection = self._load_selection(service_ids)
            duration = total_minutes(s.duration_minutes for s in selection)

        # 1. Consultar caché en Redis (NFR-01 < 1.5s)
        cache_key = self._cache_key(hairdresser_id, target_date, service_ids)
        if self.redis:
            try:
                cached_raw = self.redis.get(cache_key)
                if cached_raw:
                    data = json.loads(cached_raw)
                    data["cached"] = True
                    return self._without_past_slots(AvailabilityResponse(**data))
            except Exception:
                pass

        # 2. Calcular franjas libres desde PostgreSQL
        day_of_week = target_date.weekday()  # 0=Lunes ... 6=Domingo
        schedules = self.appt_repo.get_active_schedules_for_day(
            hairdresser_id, day_of_week
        )
        booked = self.appt_repo.get_active_appointments_for_date(
            hairdresser_id, target_date, lock_rows=False
        )

        busy = [(appt.start_time, appt.end_time) for appt in booked]
        slots: List[TimeSlotResponse] = []
        for sched in schedules:
            for slot_start, slot_end in free_slots(
                sched.start_time, sched.end_time, duration, self.SLOT_STEP_MINUTES, busy
            ):
                slots.append(
                    TimeSlotResponse(
                        start_time=slot_start, end_time=slot_end, available=True
                    )
                )

        response = AvailabilityResponse(
            hairdresser_id=hairdresser.id,
            hairdresser_name=hairdresser.full_name,
            date=target_date,
            service_id=service_ids[0] if len(service_ids) == 1 else None,
            service_ids=service_ids,
            duration_minutes=duration,
            slots=slots,
            cached=False,
        )

        # 3. Guardar resultado en Redis
        if self.redis:
            try:
                self.redis.setex(
                    cache_key,
                    self.CACHE_TTL_SECONDS,
                    response.model_dump_json(),
                )
            except Exception:
                pass

        return self._without_past_slots(response)

    # =========================================================
    # CREACIÓN DE CITA CON BLOQUEO TRANSACCIONAL (FR-02 / NFR-03)
    # =========================================================

    def create_appointment(
        self,
        payload: AppointmentCreateRequest,
        current_user: Optional[User] = None,
    ) -> AppointmentResponse:
        # Validar datos del cliente (invitado vs autenticado)
        if current_user is None:
            if not payload.guest_name or not payload.guest_phone:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Los usuarios invitados deben ingresar nombre y teléfono de contacto",
                )
            client_id = None
            guest_name = payload.guest_name.strip()
            guest_phone = payload.guest_phone.strip()
            guest_email = (
                payload.guest_email.strip().lower()
                if payload.guest_email
                else None
            )
        else:
            client_id = current_user.id
            guest_name = (
                payload.guest_name.strip()
                if payload.guest_name
                else current_user.full_name
            )
            guest_phone = (
                payload.guest_phone.strip()
                if payload.guest_phone
                else current_user.phone
            )
            guest_email = (
                payload.guest_email.strip().lower()
                if payload.guest_email
                else current_user.email
            )

        hairdresser = self.user_repo.get_by_id(payload.hairdresser_id)
        if not hairdresser or hairdresser.role != UserRole.HAIRDRESSER:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Peluquero no encontrado",
            )

        if is_past(payload.appointment_date, payload.start_time, self._now()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede reservar en una fecha u hora pasada",
            )

        selection = self._load_selection(payload.service_ids)
        price_total = total_price(s.price for s in selection)
        minutes_total = total_minutes(s.duration_minutes for s in selection)
        items = [
            AppointmentService(
                service_id=s.id,
                category=s.category,
                service_name=s.name,
                price=s.price,
                duration_minutes=s.duration_minutes,
            )
            for s in selection
        ]

        end_time = self._add_minutes(payload.start_time, minutes_total)

        # Verificar que caiga dentro del horario laboral del peluquero
        day_of_week = payload.appointment_date.weekday()
        schedules = self.appt_repo.get_active_schedules_for_day(
            payload.hairdresser_id, day_of_week
        )
        within_schedule = any(
            sched.start_time <= payload.start_time and end_time <= sched.end_time
            for sched in schedules
        )
        if not within_schedule:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La franja seleccionada está fuera del horario laboral del peluquero",
            )

        try:
            # Bloqueo pesimista (SELECT ... FOR UPDATE) sobre citas de ese peluquero/fecha
            existing_appointments = self.appt_repo.get_active_appointments_for_date(
                payload.hairdresser_id,
                payload.appointment_date,
                lock_rows=True,
            )

            conflict = any(
                self._overlaps(
                    payload.start_time, end_time, appt.start_time, appt.end_time
                )
                for appt in existing_appointments
            )
            if conflict:
                self.db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="La franja horaria seleccionada ya no está disponible. Por favor elige otro horario.",
                )

            # Reutilizar fila si existía una cita cancelada en esa misma hora exacta
            cancelled_row = self.appt_repo.get_cancelled_exact_slot(
                payload.hairdresser_id,
                payload.appointment_date,
                payload.start_time,
            )
            if cancelled_row:
                self.appt_repo.delete_items(cancelled_row.id)
                self.db.expire(cancelled_row, ["items"])
                cancelled_row.items = items
                cancelled_row.service_id = selection[0].id
                cancelled_row.total_price = price_total
                cancelled_row.total_duration_minutes = minutes_total
                cancelled_row.client_id = client_id
                cancelled_row.guest_name = guest_name
                cancelled_row.guest_phone = guest_phone
                cancelled_row.guest_email = guest_email
                cancelled_row.end_time = end_time
                cancelled_row.status = AppointmentStatus.CONFIRMED
                saved_appt = cancelled_row
            else:
                saved_appt = Appointment(
                    hairdresser_id=hairdresser.id,
                    service_id=selection[0].id,
                    items=items,
                    total_price=price_total,
                    total_duration_minutes=minutes_total,
                    client_id=client_id,
                    guest_name=guest_name,
                    guest_phone=guest_phone,
                    guest_email=guest_email,
                    appointment_date=payload.appointment_date,
                    start_time=payload.start_time,
                    end_time=end_time,
                    status=AppointmentStatus.CONFIRMED,
                )
                self.db.add(saved_appt)

            self.db.flush()
            self._enqueue_calendar(saved_appt.id, CalendarAction.CREATE)
            self.db.commit()
            self.db.refresh(saved_appt)

        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Conflicto de concurrencia: otro usuario acaba de reservar este horario.",
            )

        # Invalidar caché de Redis para esa fecha/peluquero
        self._invalidate_availability_cache(
            payload.hairdresser_id, payload.appointment_date
        )

        return self._build_appointment_response(saved_appt, hairdresser)

    # =========================================================
    # CONSULTAR, CANCELAR Y REPROGRAMAR CITAS (FR-08)
    # =========================================================

    def list_my_appointments(self, current_user: User) -> List[AppointmentResponse]:
        rows = self.appt_repo.list_client_appointments(current_user.id)
        return [
            self._build_appointment_response(appt, hairdresser)
            for appt, _, hairdresser in rows
        ]

    def cancel_appointment(
        self,
        appointment_id: int,
        current_user: Optional[User] = None,
        guest_phone: Optional[str] = None,
    ) -> AppointmentResponse:
        detail = self.appt_repo.get_appointment_detail(appointment_id)
        if not detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cita no encontrada",
            )

        appt, _, hairdresser = detail
        self._authorize_appointment_access(appt, current_user, guest_phone)

        if appt.status == AppointmentStatus.CANCELLED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La cita ya se encuentra cancelada",
            )

        appt.status = AppointmentStatus.CANCELLED
        self._enqueue_calendar(appt.id, CalendarAction.DELETE)
        self.db.commit()
        self.db.refresh(appt)

        self._invalidate_availability_cache(
            appt.hairdresser_id, appt.appointment_date
        )
        return self._build_appointment_response(appt, hairdresser)

    def reschedule_appointment(
        self,
        appointment_id: int,
        payload: AppointmentRescheduleRequest,
        current_user: Optional[User] = None,
    ) -> AppointmentResponse:
        detail = self.appt_repo.get_appointment_detail(appointment_id)
        if not detail:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Cita no encontrada",
            )

        appt, _, current_hairdresser = detail
        self._authorize_appointment_access(appt, current_user, payload.guest_phone)

        if appt.status == AppointmentStatus.CANCELLED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede reprogramar una cita cancelada",
            )

        if is_past(payload.appointment_date, payload.start_time, self._now()):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No se puede reprogramar a una fecha u hora pasada",
            )

        target_hairdresser_id = payload.hairdresser_id or appt.hairdresser_id
        target_hairdresser = self.user_repo.get_by_id(target_hairdresser_id)
        if not target_hairdresser or target_hairdresser.role != UserRole.HAIRDRESSER:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Peluquero destino no encontrado",
            )

        new_end_time = self._add_minutes(
            payload.start_time, appt.total_duration_minutes
        )
        day_of_week = payload.appointment_date.weekday()
        schedules = self.appt_repo.get_active_schedules_for_day(
            target_hairdresser_id, day_of_week
        )
        within_schedule = any(
            sched.start_time <= payload.start_time and new_end_time <= sched.end_time
            for sched in schedules
        )
        if not within_schedule:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="El nuevo horario está fuera del turno del peluquero",
            )

        old_hairdresser_id = appt.hairdresser_id
        old_date = appt.appointment_date

        try:
            existing = self.appt_repo.get_active_appointments_for_date(
                target_hairdresser_id, payload.appointment_date, lock_rows=True
            )
            conflict = any(
                other.id != appt.id
                and self._overlaps(
                    payload.start_time, new_end_time, other.start_time, other.end_time
                )
                for other in existing
            )
            if conflict:
                self.db.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="La nueva franja horaria ya está ocupada",
                )

            appt.hairdresser_id = target_hairdresser_id
            appt.appointment_date = payload.appointment_date
            appt.start_time = payload.start_time
            appt.end_time = new_end_time

            self._enqueue_calendar(appt.id, CalendarAction.UPDATE)
            self.db.commit()
            self.db.refresh(appt)
        except IntegrityError:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="La nueva franja horaria fue reservada por otro usuario",
            )

        self._invalidate_availability_cache(old_hairdresser_id, old_date)
        self._invalidate_availability_cache(
            target_hairdresser_id, payload.appointment_date
        )

        return self._build_appointment_response(appt, target_hairdresser)

    def _authorize_appointment_access(
        self,
        appt: Appointment,
        current_user: Optional[User],
        guest_phone: Optional[str],
    ) -> None:
        if current_user:
            if current_user.role == UserRole.ADMIN:
                return
            if appt.client_id == current_user.id:
                return
        if guest_phone and appt.guest_phone and guest_phone.strip() == appt.guest_phone.strip():
            return
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para modificar esta cita (inicia sesión o verifica el teléfono registrado)",
        )

    @staticmethod
    def _build_appointment_response(
        appt: Appointment, hairdresser: User
    ) -> AppointmentResponse:
        items = sorted(appt.items, key=lambda i: CATEGORY_ORDER.index(i.category))
        return AppointmentResponse(
            id=appt.id,
            hairdresser_id=appt.hairdresser_id,
            hairdresser_name=hairdresser.full_name,
            service_id=appt.service_id,
            service_name=" + ".join(i.service_name for i in items),
            service_price=appt.total_price,
            duration_minutes=appt.total_duration_minutes,
            services=[
                AppointmentItemResponse(
                    service_id=i.service_id,
                    category=i.category,
                    service_name=i.service_name,
                    price=i.price,
                    duration_minutes=i.duration_minutes,
                )
                for i in items
            ],
            total_price=appt.total_price,
            total_duration_minutes=appt.total_duration_minutes,
            client_id=appt.client_id,
            client_name=appt.guest_name or "Cliente Registrado",
            client_phone=appt.guest_phone,
            guest_email=appt.guest_email,
            appointment_date=appt.appointment_date,
            start_time=appt.start_time,
            end_time=appt.end_time,
            status=appt.status,
        )