def test_health_and_empty_analytics(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    response = client.get("/api/analytics/devices")
    assert response.status_code == 200
    assert response.json()["total_devices"] == 0
    assert response.json()["total_alerts"] == 0
    assert client.get("/analytics/devices").json() == response.json()


def test_device_lifecycle_and_analytics_response(client):
    created = client.post("/api/devices", json={
        "name": "Core Router", "ip_address": "192.168.1.1", "device_type": "router"
    })
    assert created.status_code == 201
    device_id = created.json()["id"]
    assert client.get("/api/devices?search=Core").json()[0]["id"] == device_id
    assert client.get("/api/summary").json() == {
        "total_devices": 1, "online_devices": 1, "offline_devices": 0
    }
    assert client.patch(f"/api/devices/{device_id}/status", json={"status": "offline"}).status_code == 200
    analytics = client.get("/api/analytics/devices").json()
    assert analytics["total_alerts"] == 1
    assert analytics["latest_alerts"][0]["device_name"] == "Core Router"
    assert analytics["latest_alerts"][0]["message"] == "Core Router went offline"
    assert client.post(f"/api/devices/{device_id}/probe").json()["status"] == "offline"


def test_duplicate_device_is_rejected(client):
    payload = {"name": "Router", "ip_address": "10.1.0.1", "device_type": "router"}
    assert client.post("/api/devices", json=payload).status_code == 201
    assert client.post("/api/devices", json=payload).status_code == 409