import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Optional


@dataclass
class CalendarEvent:
    summary: str
    description: str
    start: datetime
    end: datetime


class CalendarGateway:
    def create_event(self, event: CalendarEvent) -> str:
        raise NotImplementedError

    def update_event(self, event_id: str, event: CalendarEvent) -> None:
        raise NotImplementedError

    def delete_event(self, event_id: str) -> None:
        raise NotImplementedError


class FakeCalendarGateway(CalendarGateway):
    def __init__(self) -> None:
        self.events: Dict[str, CalendarEvent] = {}

    def create_event(self, event: CalendarEvent) -> str:
        event_id = uuid.uuid4().hex
        self.events[event_id] = event
        return event_id

    def update_event(self, event_id: str, event: CalendarEvent) -> None:
        self.events[event_id] = event

    def delete_event(self, event_id: str) -> None:
        self.events.pop(event_id, None)


class GoogleCalendarGateway(CalendarGateway):
    def __init__(self, calendar_id: str, credentials_file: str, timezone: str) -> None:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build

        credentials = service_account.Credentials.from_service_account_file(
            credentials_file, scopes=["https://www.googleapis.com/auth/calendar"]
        )
        self._service = build(
            "calendar", "v3", credentials=credentials, cache_discovery=False
        )
        self._calendar_id = calendar_id
        self._timezone = timezone

    def _body(self, event: CalendarEvent) -> dict:
        return {
            "summary": event.summary,
            "description": event.description,
            "start": {"dateTime": event.start.isoformat(), "timeZone": self._timezone},
            "end": {"dateTime": event.end.isoformat(), "timeZone": self._timezone},
        }

    def create_event(self, event: CalendarEvent) -> str:
        created = (
            self._service.events()
            .insert(calendarId=self._calendar_id, body=self._body(event))
            .execute()
        )
        return created["id"]

    def update_event(self, event_id: str, event: CalendarEvent) -> None:
        self._service.events().update(
            calendarId=self._calendar_id, eventId=event_id, body=self._body(event)
        ).execute()

    def delete_event(self, event_id: str) -> None:
        from googleapiclient.errors import HttpError

        try:
            self._service.events().delete(
                calendarId=self._calendar_id, eventId=event_id
            ).execute()
        except HttpError as exc:
            if exc.resp.status in (404, 410):
                return
            raise


def build_gateway(
    calendar_id: str, credentials_file: str, timezone: str
) -> Optional[CalendarGateway]:
    if not calendar_id or not credentials_file:
        return None
    return GoogleCalendarGateway(calendar_id, credentials_file, timezone)
