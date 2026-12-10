import logging
import threading
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.integrations.calendar_gateway import (
    CalendarEvent,
    CalendarGateway,
    build_gateway,
)
from app.models.domain import (
    Appointment,
    AppointmentStatus,
    CalendarSyncTask,
    CalendarTaskStatus,
)
from app.rules import backoff_seconds, plan_calendar_step

logger = logging.getLogger(__name__)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _build_event(appt: Appointment) -> CalendarEvent:
    names = " + ".join(item.service_name for item in appt.items)
    client = appt.guest_name or "Cliente"
    description = (
        f"Cliente: {client}\n"
        f"Teléfono: {appt.guest_phone or '-'}\n"
        f"Peluquero: {appt.hairdresser.full_name}\n"
        f"Servicios: {names}\n"
        f"Total: {appt.total_price:.0f}"
    )
    return CalendarEvent(
        summary=f"{names} - {client}",
        description=description,
        start=datetime.combine(appt.appointment_date, appt.start_time),
        end=datetime.combine(appt.appointment_date, appt.end_time),
    )


def _apply(gateway: CalendarGateway, task: CalendarSyncTask, appt: Optional[Appointment]) -> None:
    if appt is None:
        return
    step = plan_calendar_step(
        task.action.value,
        appt.status == AppointmentStatus.CANCELLED,
        bool(appt.google_event_id),
    )
    if step == "create":
        appt.google_event_id = gateway.create_event(_build_event(appt))
    elif step == "update":
        gateway.update_event(appt.google_event_id, _build_event(appt))
    elif step == "delete":
        gateway.delete_event(appt.google_event_id)
        appt.google_event_id = None


def _register_failure(db: Session, task_id: int, error: str, now: datetime) -> None:
    task = db.get(CalendarSyncTask, task_id)
    if task is None:
        return
    task.attempts += 1
    task.last_error = error[:500]
    if task.attempts >= settings.CALENDAR_MAX_ATTEMPTS:
        task.status = CalendarTaskStatus.FAILED
    else:
        task.next_attempt_at = now + timedelta(seconds=backoff_seconds(task.attempts))
    db.commit()


def process_one(db: Session, gateway: CalendarGateway) -> bool:
    now = _utc_now()
    task = (
        db.query(CalendarSyncTask)
        .filter(
            CalendarSyncTask.status == CalendarTaskStatus.PENDING,
            CalendarSyncTask.next_attempt_at <= now,
        )
        .order_by(CalendarSyncTask.id.asc())
        .with_for_update(skip_locked=True)
        .first()
    )
    if task is None:
        return False
    task_id = task.id
    try:
        appt = db.get(Appointment, task.appointment_id)
        _apply(gateway, task, appt)
        task.status = CalendarTaskStatus.DONE
        task.processed_at = now
        task.last_error = None
        db.commit()
    except Exception as exc:
        db.rollback()
        logger.warning("Falló la tarea de calendario %s: %s", task_id, exc)
        _register_failure(db, task_id, str(exc), now)
    return True


def _run(gateway: CalendarGateway, stop: threading.Event) -> None:
    while not stop.is_set():
        db = SessionLocal()
        try:
            while process_one(db, gateway):
                pass
        except Exception as exc:
            logger.warning("Error en el worker de calendario: %s", exc)
        finally:
            db.close()
        stop.wait(settings.CALENDAR_POLL_SECONDS)


def start_calendar_worker() -> Optional[threading.Event]:
    if not settings.calendar_enabled:
        return None
    try:
        gateway = build_gateway(
            settings.GOOGLE_CALENDAR_ID,
            settings.GOOGLE_CREDENTIALS_FILE,
            settings.TIMEZONE,
        )
    except Exception as exc:
        logger.error("No se pudo iniciar Google Calendar: %s", exc)
        return None
    if gateway is None:
        return None
    stop = threading.Event()
    threading.Thread(target=_run, args=(gateway, stop), daemon=True).start()
    return stop
