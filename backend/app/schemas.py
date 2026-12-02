import ipaddress
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus = "online"

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 2:
            raise ValueError("Device name must contain at least 2 non-whitespace characters")
        return normalized

    @field_validator("ip_address")
    @classmethod
    def validate_ip_address(cls, value: str) -> str:
        try:
            return str(ipaddress.ip_address(value.strip()))
        except ValueError as exc:
            raise ValueError("Enter a valid IPv4 or IPv6 address") from exc


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    device_type: DeviceType
    ip_address: str
    status: DeviceStatus
    created_at: datetime


class DeviceStatusUpdate(BaseModel):
    status: DeviceStatus


class DeviceSummary(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    router_count: int
    switch_count: int
    server_count: int


class ProbeResponse(BaseModel):
    device_id: str
    result: Literal["reachable", "unreachable"]
    simulated: bool


class AlertRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    device_id: str
    message: str
    severity: str
    created_at: datetime


class DeviceAlertCount(BaseModel):
    device_id: str
    device_name: str
    alert_count: int


class LatestAlert(BaseModel):
    id: int
    device_id: str
    device_name: str
    message: str
    severity: str
    created_at: datetime


class AnalyticsResponse(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    total_alerts: int
    repeated_alert_device_count: int
    device_breakdown: list[dict[str, str | int]]
    device_alert_counts: list[DeviceAlertCount]
    repeated_alert_devices: list[DeviceAlertCount]
    latest_alerts: list[LatestAlert]
