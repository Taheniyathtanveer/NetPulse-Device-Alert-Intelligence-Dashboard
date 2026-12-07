from datetime import datetime, timedelta, timezone

from app.models import Alert, Device
from app.services import DeviceService


def seed(database):
    session = database()
    router = Device(name="Edge Router", ip_address="10.0.0.1", device_type="router", status="online")
    switch = Device(name="Floor Switch", ip_address="10.0.0.2", device_type="switch", status="offline")
    server = Device(name="App Server", ip_address="10.0.0.3", device_type="server", status="online")
    session.add_all([router, switch, server])
    session.flush()
    now = datetime.now(timezone.utc)
    session.add_all([
        Alert(device_id=router.id, message="First outage", created_at=now - timedelta(minutes=2)),
        Alert(device_id=router.id, message="Second outage", created_at=now - timedelta(minutes=1)),
        Alert(device_id=switch.id, message="Switch unavailable", created_at=now),
    ])
    session.commit()
    session.close()


def test_grouped_totals_and_alert_counts_include_devices_without_alerts(database):
    seed(database)
    session = database()
    result = DeviceService(session).analytics()
    session.close()

    assert (result["total_devices"], result["online_devices"], result["offline_devices"]) == (3, 2, 1)
    assert result["device_counts_by_type"] == [
        {"device_type": "router", "online": 1, "offline": 0},
        {"device_type": "switch", "online": 0, "offline": 1},
        {"device_type": "server", "online": 1, "offline": 0},
    ]
    assert result["device_counts_by_type_status"] == [
        {"device_type": "router", "status": "online", "count": 1},
        {"device_type": "server", "status": "online", "count": 1},
        {"device_type": "switch", "status": "offline", "count": 1},
    ]
    assert result["alerts_per_device"] == [
        {"device_id": 3, "device_name": "App Server", "alert_count": 0},
        {"device_id": 1, "device_name": "Edge Router", "alert_count": 2},
        {"device_id": 2, "device_name": "Floor Switch", "alert_count": 1},
    ]


def test_repeated_and_latest_alerts(database):
    seed(database)
    session = database()
    result = DeviceService(session).analytics()
    session.close()

    assert result["total_alerts"] == 3
    assert result["repeated_alert_devices"] == [
        {"device_id": 1, "device_name": "Edge Router", "alert_count": 2}
    ]
    assert [alert["message"] for alert in result["latest_alerts"]] == [
        "Switch unavailable", "Second outage"
    ]


def test_empty_database_returns_zero_totals_and_empty_alerts(database):
    session = database()
    result = DeviceService(session).analytics()
    session.close()

    assert result["total_devices"] == result["online_devices"] == result["offline_devices"] == 0
    assert result["total_alerts"] == 0
    assert result["device_counts_by_type"] == [
        {"device_type": "router", "online": 0, "offline": 0},
        {"device_type": "switch", "online": 0, "offline": 0},
        {"device_type": "server", "online": 0, "offline": 0},
    ]
    assert result["alerts_per_device"] == []
    assert result["repeated_alert_devices"] == []
    assert result["latest_alerts"] == []