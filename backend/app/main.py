from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_session, initialize_database
from app.logging_config import RequestTracingMiddleware, configure_logging
from app.repository import DeviceRepository
from app.schemas import (
    AlertRead,
    DeviceCreate,
    DeviceRead,
    DeviceStatus,
    DeviceStatusUpdate,
    DeviceSummary,
    DeviceType,
    ProbeResponse,
)
from app.service import DeviceService, DuplicateDeviceError


initialize_database()
configure_logging()
app = FastAPI(title="NetPulse API — Demo 05", version="1.0.0")
app.add_middleware(RequestTracingMiddleware)


def get_device_service(session: Annotated[Session, Depends(get_session)]) -> DeviceService:
    return DeviceService(DeviceRepository(session))


Service = Annotated[DeviceService, Depends(get_device_service)]


@app.get("/")
def root():
    return {"message": "NetPulse API — Demo 05", "docs": "/docs"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/devices", response_model=list[DeviceRead])
def list_devices(
    service: Service,
    status: DeviceStatus | None = None,
    device_type: DeviceType | None = None,
    search: str | None = Query(None, min_length=1, max_length=120),
    limit: int | None = Query(None, ge=1, le=100),
    offset: int | None = Query(None, ge=0),
):
    return service.list_devices(status, device_type, search, limit, offset)


@app.post("/devices", response_model=DeviceRead, status_code=201)
def register_device(payload: DeviceCreate, service: Service):
    try:
        return service.register_device(payload)
    except DuplicateDeviceError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.get("/devices/summary", response_model=DeviceSummary)
def device_summary(service: Service):
    return service.repository.counts()


@app.get("/devices/{device_id}/probe", response_model=ProbeResponse)
def probe_device(device_id: str, service: Service):
    device = service.repository.get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return service.probe(device)


@app.get("/devices/{device_id}", response_model=DeviceRead)
def get_device(device_id: str, service: Service):
    device = service.repository.get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@app.patch("/devices/{device_id}/status", response_model=DeviceRead)
def update_device_status(device_id: str, payload: DeviceStatusUpdate, service: Service):
    device = service.repository.get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return service.update_status(device, payload.status)


@app.get("/alerts", response_model=list[AlertRead])
def list_alerts(service: Service):
    return service.repository.list_alerts()
