from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


DeviceType = Literal["router", "switch", "server"]
DeviceStatus = Literal["online", "offline"]


class DeviceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    ip_address: str = Field(min_length=1, max_length=45)
    device_type: DeviceType


class DeviceStatusUpdate(BaseModel):
    status: DeviceStatus


class DeviceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    ip_address: str
    device_type: DeviceType
    status: DeviceStatus
    created_at: datetime


class AlertRead(BaseModel):
    id: int
    device_id: int
    device_name: str
    message: str
    created_at: datetime


class DeviceTypeCount(BaseModel):
    device_type: DeviceType
    online: int
    offline: int


class AlertDeviceCount(BaseModel):
    device_id: int
    device_name: str
    alert_count: int


class DeviceAnalytics(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int
    device_counts_by_type: list[DeviceTypeCount]
    device_counts_by_type_status: list[dict[str, str | int]]
    total_alerts: int
    alerts_per_device: list[AlertDeviceCount]
    repeated_alert_devices: list[AlertDeviceCount]
    latest_alerts: list[AlertRead]


class InventorySummary(BaseModel):
    total_devices: int
    online_devices: int
    offline_devices: int


class ProbeResult(BaseModel):
    device_id: int
    status: DeviceStatus
    message: str