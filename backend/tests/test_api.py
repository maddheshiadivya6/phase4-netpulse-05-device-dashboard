from sqlalchemy import select

import json

from app.demo_data import DEVICES, seed_devices
from app.models import Device


def test_seed_is_repeatable_and_keeps_exact_dataset(session):
    session.add(Device(name="Existing device", device_type="server", ip_address="10.1.1.1", status="online"))
    session.commit()
    assert seed_devices(session) == (15, 0)
    assert seed_devices(session) == (0, 15)
    records = session.scalars(select(Device)).all()
    assert len(records) == 16
    assert session.scalar(select(Device).where(Device.name == "Existing device")) is not None
    assert {
        (row.name, row.device_type, row.ip_address, row.status)
        for row in records if row.name != "Existing device"
    } == set(DEVICES)


def test_list_search_filters_and_pagination(client, session):
    seed_devices(session)

    all_devices = client.get("/devices").json()
    assert len(all_devices) == 15
    assert all_devices == sorted(all_devices, key=lambda device: device["id"])
    assert len(client.get("/devices", params={"status": "offline"}).json()) == 4
    assert len(client.get("/devices", params={"device_type": "router"}).json()) == 5
    assert {
        device["name"] for device in client.get("/devices", params={"search": "Cisco"}).json()
    } == {"Cisco-Core-Router-01", "Cisco-Edge-Switch-01"}
    assert client.get(
        "/devices",
        params={"search": "Cisco", "status": "online", "device_type": "router"},
    ).json()[0]["name"] == "Cisco-Core-Router-01"
    assert client.get("/devices", params={"search": "not-a-device"}).json() == []
    assert len(client.get("/devices", params={"limit": 5, "offset": 5}).json()) == 5
    assert len(client.get("/devices", params={"offset": 1}).json()) == 14
    assert client.get("/devices", params={"limit": 101}).status_code == 422
    assert client.get("/devices", params={"limit": 0}).status_code == 422
    assert client.get("/devices", params={"offset": -1}).status_code == 422
    traced = client.get("/devices", headers={"X-Request-ID": "demo-request-123"})
    assert traced.headers["x-request-id"] == "demo-request-123"


def test_offset_without_limit_uses_configured_page_size(client, session):
    from app.config import DEFAULT_PAGE_SIZE

    session.add_all(
        Device(name=f"Test device {i}", device_type="server", ip_address=f"10.2.0.{i}", status="online")
        for i in range(1, 31)
    )
    session.commit()
    all_devices = client.get("/devices").json()
    page = client.get("/devices", params={"offset": 1}).json()
    assert len(page) == DEFAULT_PAGE_SIZE
    assert [row["id"] for row in page] == [row["id"] for row in all_devices[1:1 + DEFAULT_PAGE_SIZE]]


def test_registration_lookup_summary_and_probe(client):
    payload = {"name": "Chennai-Edge-Router", "device_type": "router", "ip_address": "192.168.80.10"}
    created = client.post("/devices", json=payload)
    assert created.status_code == 201
    device = created.json()
    assert device["status"] == "online"
    assert client.get(f"/devices/{device['id']}").json() == device
    assert client.post("/devices", json=payload).status_code == 409
    assert client.post("/devices", json={**payload, "name": "Another"}).status_code == 409
    assert client.post("/devices", json={**payload, "ip_address": "invalid"}).status_code == 422
    assert client.post("/devices", json={**payload, "device_type": "firewall"}).status_code == 422
    assert client.post("/devices", json={**payload, "name": "  "}).status_code == 422
    assert client.get("/devices/summary").json() == {
        "total_devices": 1, "online_devices": 1, "offline_devices": 0,
        "router_count": 1, "switch_count": 0, "server_count": 0,
    }
    assert client.get(f"/devices/{device['id']}/probe").json() == {
        "device_id": device["id"], "result": "reachable", "simulated": True,
    }
    assert client.get("/devices/missing").status_code == 404
    assert client.get("/devices/missing/probe").status_code == 404


def test_status_transition_creates_one_persistent_alert(client):
    device_id = client.post("/devices", json={
        "name": "Test Router", "device_type": "router", "ip_address": "192.168.1.11",
    }).json()["id"]
    assert client.get(f"/devices/{device_id}/probe").json()["result"] == "unreachable"
    assert client.patch(f"/devices/{device_id}/status", json={"status": "offline"}).json()["status"] == "offline"
    assert client.get(f"/devices/{device_id}").json()["status"] == "offline"
    assert client.patch(f"/devices/{device_id}/status", json={"status": "offline"}).status_code == 200
    alerts = client.get("/alerts").json()
    assert len(alerts) == 1
    assert alerts[0]["device_id"] == device_id
    assert alerts[0]["message"] == "Device Test Router is offline"
    assert client.patch(f"/devices/{device_id}/status", json={"status": "online"}).status_code == 200
    assert client.patch(f"/devices/{device_id}/status", json={"status": "offline"}).status_code == 200
    assert len(client.get("/alerts").json()) == 2
    assert client.patch("/devices/missing/status", json={"status": "offline"}).status_code == 404
    assert client.patch(f"/devices/{device_id}/status", json={"status": "bad"}).status_code == 422


def test_structured_request_logging_and_invalid_request_id(client, monkeypatch):
    import logging
    from io import StringIO

    from app.logging_config import JsonFormatter

    output = StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(JsonFormatter())
    request_logger = logging.getLogger("netpulse.request")
    monkeypatch.setattr(request_logger, "handlers", [handler])
    response = client.get("/devices", headers={"X-Request-ID": "invalid request id"})
    assert response.status_code == 200
    assert response.headers["x-request-id"] != "invalid request id"
    record = json.loads(output.getvalue().strip())
    assert record["event"] == "request_completed"
    assert record["request_id"] == response.headers["x-request-id"]
    assert record["method"] == "GET"
    assert record["path"] == "/devices"
    assert record["status_code"] == 200
    assert record["duration_ms"] >= 0


def test_service_logs_include_request_id(client, monkeypatch):
    import logging
    from io import StringIO

    from app.logging_config import JsonFormatter

    output = StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(JsonFormatter())
    service_logger = logging.getLogger("netpulse.devices")
    monkeypatch.setattr(service_logger, "handlers", [handler])
    response = client.post(
        "/devices",
        headers={"X-Request-ID": "registration-123"},
        json={"name": "Office Router", "device_type": "router", "ip_address": "10.10.0.1"},
    )
    assert response.status_code == 201
    record = json.loads(output.getvalue().strip())
    assert record["event"] == "device_registered"
    assert record["request_id"] == "registration-123"
    assert record["device_id"] == response.json()["id"]
