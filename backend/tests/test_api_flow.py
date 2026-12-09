import os
import random
import uuid
from datetime import date, timedelta

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

if not os.environ.get("DATABASE_URL"):
    pytest.skip("Requiere la base de datos de Docker", allow_module_level=True)

from fastapi.testclient import TestClient

from app.main import app

API = "/api/v1"
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 32


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def login(client, email, password):
    response = client.post(f"{API}/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def random_slot():
    day = date.today() + timedelta(days=random.randint(10, 80))
    while day.weekday() == 6:
        day += timedelta(days=1)
    hour = random.randint(8, 15)
    return day.isoformat(), f"{hour:02d}:00:00"


def services_by_category(client):
    response = client.get(f"{API}/servicios")
    assert response.status_code == 200
    result = {}
    for item in response.json():
        result.setdefault(item["category"], item)
    return result


def first_hairdresser(client):
    return client.get(f"{API}/peluqueros/disponibles").json()[0]["id"]


def test_catalog_is_sorted_and_active_only(client):
    items = client.get(f"{API}/servicios").json()
    order = ["CORTE", "BARBA", "COLOR", "TRATAMIENTO"]
    positions = [order.index(i["category"]) for i in items]
    assert positions == sorted(positions)
    assert all(i["is_active"] for i in items)


def test_only_admin_manages_catalog(client):
    admin = login(client, "admin@system.com", "Admin2026!")
    user = login(client, "user@system.com", "User2026!")
    body = {
        "name": f"Corte {uuid.uuid4().hex[:6]}",
        "category": "CORTE",
        "price": 30000,
        "duration_minutes": 40,
    }
    assert client.post(f"{API}/admin/servicios", json=body, headers=user).status_code == 403
    created = client.post(f"{API}/admin/servicios", json=body, headers=admin)
    assert created.status_code == 201
    duplicate = client.post(f"{API}/admin/servicios", json=body, headers=admin)
    assert duplicate.status_code == 409

    service_id = created.json()["id"]
    good = client.post(
        f"{API}/admin/servicios/{service_id}/imagen",
        files={"file": ("a.png", PNG, "image/png")},
        headers=admin,
    )
    assert good.status_code == 200
    assert good.json()["image_url"].startswith("/uploads/")
    bad = client.post(
        f"{API}/admin/servicios/{service_id}/imagen",
        files={"file": ("a.png", b"no soy una imagen", "image/png")},
        headers=admin,
    )
    assert bad.status_code == 400

    hidden = client.patch(
        f"{API}/admin/servicios/{service_id}", json={"is_active": False}, headers=admin
    )
    assert hidden.status_code == 200
    assert service_id not in [s["id"] for s in client.get(f"{API}/servicios").json()]


def test_booking_with_two_services_sums_totals(client):
    catalog = services_by_category(client)
    corte, barba = catalog["CORTE"], catalog["BARBA"]
    day, start = random_slot()
    payload = {
        "hairdresser_id": first_hairdresser(client),
        "service_ids": [corte["id"], barba["id"]],
        "appointment_date": day,
        "start_time": start,
        "guest_name": "Invitado Prueba",
        "guest_phone": "3001234567",
    }
    response = client.post(f"{API}/reservas", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["total_price"] == corte["price"] + barba["price"]
    assert data["total_duration_minutes"] == corte["duration_minutes"] + barba["duration_minutes"]
    assert [s["category"] for s in data["services"]] == ["CORTE", "BARBA"]

    overlap = client.post(f"{API}/reservas", json=payload)
    assert overlap.status_code == 409

    cancel = client.patch(
        f"{API}/reservas/{data['id']}/cancelar", json={"guest_phone": "3001234567"}
    )
    assert cancel.status_code == 200
    again = client.post(f"{API}/reservas", json=payload)
    assert again.status_code == 201


def test_two_services_of_same_category_are_rejected(client):
    admin = login(client, "admin@system.com", "Admin2026!")
    other = client.post(
        f"{API}/admin/servicios",
        json={
            "name": f"Corte {uuid.uuid4().hex[:6]}",
            "category": "CORTE",
            "price": 20000,
            "duration_minutes": 20,
        },
        headers=admin,
    ).json()
    corte = services_by_category(client)["CORTE"]
    day, start = random_slot()
    response = client.post(
        f"{API}/reservas",
        json={
            "hairdresser_id": first_hairdresser(client),
            "service_ids": [corte["id"], other["id"]],
            "appointment_date": day,
            "start_time": start,
            "guest_name": "Invitado Prueba",
            "guest_phone": "3001234567",
        },
    )
    assert response.status_code == 400


def test_past_dates_are_rejected(client):
    corte = services_by_category(client)["CORTE"]
    response = client.post(
        f"{API}/reservas",
        json={
            "hairdresser_id": first_hairdresser(client),
            "service_ids": [corte["id"]],
            "appointment_date": (date.today() - timedelta(days=3)).isoformat(),
            "start_time": "10:00:00",
            "guest_name": "Invitado Prueba",
            "guest_phone": "3001234567",
        },
    )
    assert response.status_code == 400
