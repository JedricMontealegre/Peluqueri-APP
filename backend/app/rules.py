from datetime import date, datetime, time, timedelta
from typing import Iterable, List, Optional, Sequence, Tuple


class SelectionError(ValueError):
    pass


def add_minutes(base_time: time, minutes: int) -> time:
    dt = datetime.combine(date.today(), base_time) + timedelta(minutes=minutes)
    return dt.time()


def overlaps(start_a: time, end_a: time, start_b: time, end_b: time) -> bool:
    return start_a < end_b and end_a > start_b


def validate_selection(categories: Sequence[str]) -> None:
    if not categories:
        raise SelectionError("Debes elegir al menos un servicio")
    if len(set(categories)) != len(categories):
        raise SelectionError("Solo puedes elegir un servicio por categoría")


def total_price(prices: Iterable[float]) -> float:
    return float(sum(prices))


def total_minutes(durations: Iterable[int]) -> int:
    return int(sum(durations))


def free_slots(
    shift_start: time,
    shift_end: time,
    duration: int,
    step: int,
    busy: Iterable[Tuple[time, time]],
) -> List[Tuple[time, time]]:
    busy = list(busy)
    result: List[Tuple[time, time]] = []
    cursor = shift_start
    while True:
        slot_end = add_minutes(cursor, duration)
        if slot_end <= cursor or slot_end > shift_end:
            break
        if not any(overlaps(cursor, slot_end, b_start, b_end) for b_start, b_end in busy):
            result.append((cursor, slot_end))
        next_cursor = add_minutes(cursor, step)
        if next_cursor <= cursor:
            break
        cursor = next_cursor
    return result


def detect_image_extension(data: bytes) -> Optional[str]:
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def is_past(target_date: date, start: time, now: datetime) -> bool:
    return datetime.combine(target_date, start) <= now


def backoff_seconds(attempts: int) -> int:
    return min(30 * 2 ** (attempts - 1), 1800)


def plan_calendar_step(action: str, is_cancelled: bool, has_event_id: bool) -> str:
    if action == "DELETE" or is_cancelled:
        return "delete" if has_event_id else "none"
    return "update" if has_event_id else "create"
