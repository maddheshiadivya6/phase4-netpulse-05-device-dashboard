from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import Alert, Device


class DeviceRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_devices(
        self,
        status: str | None = None,
        device_type: str | None = None,
        search: str | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Device]:
        statement = select(Device)
        if status:
            statement = statement.where(Device.status == status)
        if device_type:
            statement = statement.where(Device.device_type == device_type)
        if search:
            term = f"%{search.strip()}%"
            statement = statement.where(or_(Device.name.ilike(term), Device.ip_address.ilike(term)))
        statement = statement.order_by(Device.id)
        if limit is not None:
            statement = statement.offset(offset).limit(limit)
        return list(self.session.scalars(statement).all())

    def get(self, device_id: str) -> Device | None:
        return self.session.get(Device, device_id)

    def find_duplicate(self, name: str, ip_address: str) -> Device | None:
        return self.session.scalar(
            select(Device).where(or_(Device.name == name, Device.ip_address == ip_address))
        )

    def add(self, device: Device) -> Device:
        self.session.add(device)
        self.session.commit()
        self.session.refresh(device)
        return device

    def update_status(self, device: Device, status: str, alert: Alert | None) -> Device:
        device.status = status
        if alert is not None:
            self.session.add(alert)
        self.session.commit()
        self.session.refresh(device)
        return device

    def list_alerts(self) -> list[Alert]:
        return list(self.session.scalars(select(Alert).order_by(Alert.created_at, Alert.id)).all())

    def counts(self) -> dict[str, int]:
        rows = self.session.execute(
            select(Device.status, Device.device_type, func.count(Device.id))
            .group_by(Device.status, Device.device_type)
        ).all()
        counts = {
            "total_devices": 0,
            "online_devices": 0,
            "offline_devices": 0,
            "router_count": 0,
            "switch_count": 0,
            "server_count": 0,
        }
        for status, device_type, count in rows:
            counts["total_devices"] += count
            if status in ("online", "offline"):
                counts[f"{status}_devices"] += count
            if device_type in ("router", "switch", "server"):
                counts[f"{device_type}_count"] += count
        return counts
