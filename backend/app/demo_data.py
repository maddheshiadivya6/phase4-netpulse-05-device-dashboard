from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Alert, Device


DEVICES = (
    ("Cisco-Core-Router-01", "router", "192.168.60.11", "online"),
    ("Branch-Router-02", "router", "192.168.60.12", "offline"),
    ("Office-Router-03", "router", "192.168.60.13", "online"),
    ("Edge-Router-04", "router", "192.168.60.14", "online"),
    ("Lab-Router-05", "router", "192.168.60.15", "offline"),
    ("Cisco-Edge-Switch-01", "switch", "10.20.60.21", "online"),
    ("Floor-Switch-02", "switch", "10.20.60.22", "online"),
    ("Branch-Switch-03", "switch", "10.20.60.23", "offline"),
    ("Lab-Switch-04", "switch", "10.20.60.24", "online"),
    ("Access-Switch-05", "switch", "10.20.60.25", "online"),
    ("App-Server-01", "server", "172.16.60.31", "online"),
    ("Database-Server-02", "server", "172.16.60.32", "online"),
    ("Backup-Server-03", "server", "172.16.60.33", "offline"),
    ("File-Server-04", "server", "172.16.60.34", "online"),
    ("Monitoring-Server-05", "server", "172.16.60.35", "online"),
)

DEMO_ALERTS = (
    ("demo-cisco-core-1", "Cisco-Core-Router-01", "Packet loss above 5%", "high"),
    ("demo-cisco-core-2", "Cisco-Core-Router-01", "Packet loss above 10%", "critical"),
    ("demo-branch-router", "Branch-Router-02", "Device health check failed", "high"),
    ("demo-app-server", "App-Server-01", "CPU utilization above 85%", "medium"),
)


def seed_devices(session: Session) -> tuple[int, int]:
    inserted = skipped = 0
    for name, device_type, ip_address, status in DEVICES:
        existing = session.scalar(
            select(Device).where((Device.name == name) | (Device.ip_address == ip_address))
        )
        if existing:
            skipped += 1
            continue
        session.add(
            Device(name=name, device_type=device_type, ip_address=ip_address, status=status)
        )
        inserted += 1
    session.commit()
    return inserted, skipped


def seed_demo_alerts(session: Session) -> tuple[int, int]:
    inserted = skipped = 0
    for demo_key, device_name, message, severity in DEMO_ALERTS:
        existing = session.scalar(select(Alert.id).where(Alert.demo_key == demo_key))
        if existing is not None:
            skipped += 1
            continue
        device = session.scalar(select(Device).where(Device.name == device_name))
        if device is None:
            raise ValueError(f"Cannot create demo alert; seeded device is missing: {device_name}")
        session.add(
            Alert(
                device_id=device.id,
                message=f"DEMO: {message}",
                severity=severity,
                is_demo=True,
                demo_key=demo_key,
            )
        )
        inserted += 1
    session.commit()
    return inserted, skipped
