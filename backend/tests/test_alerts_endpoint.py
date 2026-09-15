import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_alerts():
    """Test GET /alerts returns active list of threshold alerts based on real environmental data."""
    # Test with threshold_aqi=1 to trigger alert against live AQI
    response = client.get("/alerts", params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold_aqi": 1})
    assert response.status_code == 200
    data = response.json()
    assert "alerts" in data
    assert isinstance(data["alerts"], list)
    assert len(data["alerts"]) >= 1
    assert "city" in data["alerts"][0]
    assert "aqi" in data["alerts"][0]

def test_dismiss_alert():
    """Test DELETE /alerts/{id} dynamically dismisses specific alert."""
    response = client.get("/alerts", params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold_aqi": 1})
    assert response.status_code == 200
    alerts = response.json()["alerts"]
    if alerts:
        alert_id = alerts[0]["id"]
        del_response = client.delete(f"/alerts/{alert_id}")
        assert del_response.status_code == 200
        assert del_response.json()["status"] == "success"

        # Verify it is no longer returned in GET /alerts
        get_res = client.get("/alerts", params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold_aqi": 1})
        remaining_alerts = get_res.json()["alerts"]
        assert not any(a["id"] == alert_id for a in remaining_alerts)
