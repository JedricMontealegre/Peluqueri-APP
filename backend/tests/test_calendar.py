from datetime import datetime

from app.integrations.calendar_gateway import CalendarEvent, FakeCalendarGateway
from app.rules import backoff_seconds, plan_calendar_step


def test_plan_create_when_no_event():
    assert plan_calendar_step("CREATE", False, False) == "create"


def test_plan_update_when_event_exists():
    assert plan_calendar_step("CREATE", False, True) == "update"
    assert plan_calendar_step("UPDATE", False, True) == "update"


def test_plan_update_without_event_creates():
    assert plan_calendar_step("UPDATE", False, False) == "create"


def test_plan_cancelled_deletes_or_skips():
    assert plan_calendar_step("CREATE", True, True) == "delete"
    assert plan_calendar_step("CREATE", True, False) == "none"
    assert plan_calendar_step("UPDATE", True, True) == "delete"


def test_plan_delete():
    assert plan_calendar_step("DELETE", False, True) == "delete"
    assert plan_calendar_step("DELETE", False, False) == "none"


def test_backoff_grows_and_is_capped():
    assert [backoff_seconds(n) for n in (1, 2, 3)] == [30, 60, 120]
    assert backoff_seconds(20) == 1800


def test_fake_gateway_roundtrip():
    gateway = FakeCalendarGateway()
    event = CalendarEvent("a", "b", datetime(2026, 12, 1, 9), datetime(2026, 12, 1, 10))
    event_id = gateway.create_event(event)
    assert event_id in gateway.events
    gateway.update_event(event_id, CalendarEvent("c", "b", event.start, event.end))
    assert gateway.events[event_id].summary == "c"
    gateway.delete_event(event_id)
    gateway.delete_event(event_id)
    assert gateway.events == {}
