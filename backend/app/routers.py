import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .database import get_db
from .models import Alert, Device
from .repositories import DeviceRepository
from .schemas import AlertRead, DeviceAnalytics, DeviceCreate, DeviceRead, DeviceStatusUpdate, InventorySummary, ProbeResult
from .services import DeviceService


router = APIRouter()
analytics_router = APIRouter()


@router.get("/health")
def health():
    return {"status": "ok"}


@router.post("/devices", response_model=DeviceRead, status_code=201)
def register_device(payload: DeviceCreate, database: Session = Depends(get_db)):
    device = Device(**payload.model_dump(), status="online")
    try:
        return DeviceRepository(database).add(device)
    except IntegrityError as error:
        database.rollback()
        raise HTTPException(status_code=409, detail="A device with this name or IP address already exists") from error


@router.get("/devices", response_model=list[DeviceRead])
def list_devices(
    search: str | None = None,
    device_type: str | None = Query(default=None, pattern="^(router|switch|server)$"),
    status: str | None = Query(default=None, pattern="^(online|offline)$"),
    database: Session = Depends(get_db),
):
    return DeviceRepository(database).list(search, device_type, status)


@router.get("/devices/{device_id}", response_model=DeviceRead)
def get_device(device_id: int, database: Session = Depends(get_db)):
    device = DeviceRepository(database).get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.patch("/devices/{device_id}/status", response_model=DeviceRead)
def update_device_status(device_id: int, payload: DeviceStatusUpdate, database: Session = Depends(get_db)):
    repository = DeviceRepository(database)
    device = repository.get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    previous_status = device.status
    device.status = payload.status
    if previous_status == "online" and payload.status == "offline":
        database.add(Alert(device_id=device.id, message=f"{device.name} went offline"))
    return repository.save(device)


@router.get("/alerts", response_model=list[AlertRead])
def list_alerts(database: Session = Depends(get_db)):
    return [
        {"id": alert.id, "device_id": alert.device_id, "device_name": name,
         "message": alert.message, "created_at": alert.created_at}
        for alert, name in DeviceRepository(database).alerts()
    ]


@router.get("/summary", response_model=InventorySummary)
def inventory_summary(database: Session = Depends(get_db)):
    analytics = DeviceService(database).analytics()
    return {key: analytics[key] for key in ("total_devices", "online_devices", "offline_devices")}


@router.get("/analytics/devices", response_model=DeviceAnalytics)
def device_analytics(database: Session = Depends(get_db)):
    return DeviceService(database).analytics()


@analytics_router.get("/analytics/devices", response_model=DeviceAnalytics)
def device_analytics_direct(database: Session = Depends(get_db)):
    return DeviceService(database).analytics()


@router.post("/devices/{device_id}/probe", response_model=ProbeResult)
async def probe_device(device_id: int, database: Session = Depends(get_db)):
    device = DeviceRepository(database).get(device_id)
    if device is None:
        raise HTTPException(status_code=404, detail="Device not found")
    await asyncio.sleep(0.05)
    return {"device_id": device.id, "status": device.status, "message": "Simulated probe completed"}