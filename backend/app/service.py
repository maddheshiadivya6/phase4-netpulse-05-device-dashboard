import ipaddress
import logging

from sqlalchemy.exc import IntegrityError

from app.config import DEFAULT_PAGE_SIZE
from app.models import Alert, Device
from app.repository import DeviceRepository
from app.schemas import DeviceCreate


logger = logging.getLogger("netpulse.devices")


class DuplicateDeviceError(Exception):
    pass


class DeviceService:
    def __init__(self, repository: DeviceRepository):
        self.repository = repository

    def list_devices(self, status=None, device_type=None, search=None, limit=None, offset=None):
        effective_limit = limit if limit is not None else (
            DEFAULT_PAGE_SIZE if offset is not None else None
        )
        return self.repository.list_devices(
            status=status,
            device_type=device_type,
            search=search,
            limit=effective_limit,
            offset=offset or 0,
        )

    def register_device(self, payload: DeviceCreate) -> Device:
        if self.repository.find_duplicate(payload.name, payload.ip_address):
            raise DuplicateDeviceError("A device with this name or IP address already exists")
        device = Device(**payload.model_dump())
        try:
            result = self.repository.add(device)
        except IntegrityError as exc:
            self.repository.session.rollback()
            if self.repository.find_duplicate(payload.name, payload.ip_address):
                raise DuplicateDeviceError(
                    "A device with this name or IP address already exists"
                ) from exc
            raise
        logger.info("device_registered", extra={"device_id": result.id})
        return result

    def update_status(self, device: Device, status: str) -> Device:
        if device.status == status:
            return device
        alert = None
        if device.status == "online" and status == "offline":
            alert = Alert(
                device_id=device.id,
                message=f"Device {device.name} is offline",
                severity="high",
                is_demo=False,
            )
        updated = self.repository.update_status(device, status, alert)
        logger.info("device_status_changed", extra={"device_id": device.id, "status": status})
        return updated

    def probe(self, device: Device) -> dict[str, str | bool]:
        # A simulated probe uses the parity of the address's final byte; it never contacts the device.
        final_byte = ipaddress.ip_address(device.ip_address).packed[-1]
        return {
            "device_id": device.id,
            "result": "reachable" if final_byte % 2 == 0 else "unreachable",
            "simulated": True,
        }
