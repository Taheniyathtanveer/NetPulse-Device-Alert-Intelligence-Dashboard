from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session

from .models import Alert, Device
from .repositories import DeviceRepository


DEVICE_TYPES = ("router", "switch", "server")


class DeviceService:
    def __init__(self, database: Session):
        self.database = database
        self.devices = DeviceRepository(database)

    def analytics(self):
        known_type = or_(*(Device.device_type == item for item in DEVICE_TYPES))
        totals = self.database.execute(
            select(
                func.count(Device.id),
                func.coalesce(func.sum(case((and_(Device.status == "online", known_type), 1), else_=0)), 0),
                func.coalesce(func.sum(case((and_(Device.status == "offline", known_type), 1), else_=0)), 0),
            )
        ).one()

        grouped_rows = self.database.execute(
            select(Device.device_type, Device.status, func.count(Device.id))
            .where(or_(Device.status == "online", Device.status == "offline"))
            .group_by(Device.device_type, Device.status)
            .order_by(Device.device_type, Device.status)
        ).all()
        grouped = {(device_type, status): count for device_type, status, count in grouped_rows}
        type_totals = [
            {"device_type": device_type, "online": grouped.get((device_type, "online"), 0),
             "offline": grouped.get((device_type, "offline"), 0)}
            for device_type in DEVICE_TYPES
        ]

        alert_counts = (
            select(Alert.device_id.label("device_id"), func.count(Alert.id).label("alert_count"))
            .group_by(Alert.device_id)
            .subquery()
        )
        per_device_rows = self.database.execute(
            select(Device.id, Device.name, func.coalesce(alert_counts.c.alert_count, 0).label("alert_count"))
            .outerjoin(alert_counts, alert_counts.c.device_id == Device.id)
            .order_by(Device.name)
        ).all()

        repeated_rows = self.database.execute(
            select(Device.id, Device.name, func.count(Alert.id).label("alert_count"))
            .join(Alert, Alert.device_id == Device.id)
            .group_by(Device.id, Device.name)
            .having(func.count(Alert.id) > 1)
            .order_by(func.count(Alert.id).desc(), Device.name)
        ).all()

        latest_alert_id = (
            select(Alert.id)
            .where(Alert.device_id == Device.id)
            .order_by(Alert.created_at.desc(), Alert.id.desc())
            .limit(1)
            .correlate(Device)
            .scalar_subquery()
        )
        latest_rows = self.database.execute(
            select(Alert.id, Alert.device_id, Device.name, Alert.message, Alert.created_at)
            .join(Device, Alert.device_id == Device.id)
            .where(Alert.id == latest_alert_id)
            .order_by(Alert.created_at.desc(), Alert.id.desc())
            .limit(8)
        ).all()

        return {
            "total_devices": totals[0] or 0,
            "online_devices": totals[1] or 0,
            "offline_devices": totals[2] or 0,
            "device_counts_by_type": type_totals,
            "device_counts_by_type_status": [
                {"device_type": device_type, "status": status, "count": count}
                for device_type, status, count in grouped_rows
            ],
            "total_alerts": self.database.scalar(select(func.count(Alert.id))) or 0,
            "alerts_per_device": [
                {"device_id": row.id, "device_name": row.name, "alert_count": row.alert_count}
                for row in per_device_rows
            ],
            "repeated_alert_devices": [
                {"device_id": row.id, "device_name": row.name, "alert_count": row.alert_count}
                for row in repeated_rows
            ],
            "latest_alerts": [
                {"id": row.id, "device_id": row.device_id, "device_name": row.name,
                 "message": row.message, "created_at": row.created_at}
                for row in latest_rows
            ],
        }