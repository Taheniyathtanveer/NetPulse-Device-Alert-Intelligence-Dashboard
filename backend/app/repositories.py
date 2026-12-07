from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Alert, Device


class DeviceRepository:
    def __init__(self, database: Session):
        self.database = database

    def list(self, search: str | None = None, device_type: str | None = None, status: str | None = None):
        statement = select(Device)
        if search:
            statement = statement.where(Device.name.ilike(f"%{search}%") | Device.ip_address.ilike(f"%{search}%"))
        if device_type:
            statement = statement.where(Device.device_type == device_type)
        if status:
            statement = statement.where(Device.status == status)
        return list(self.database.scalars(statement.order_by(Device.name)).all())

    def get(self, device_id: int):
        return self.database.get(Device, device_id)

    def add(self, device: Device):
        self.database.add(device)
        self.database.commit()
        self.database.refresh(device)
        return device

    def save(self, device: Device):
        self.database.commit()
        self.database.refresh(device)
        return device

    def alerts(self):
        statement = select(Alert, Device.name).join(Device).order_by(Alert.created_at.desc(), Alert.id.desc())
        return self.database.execute(statement).all()