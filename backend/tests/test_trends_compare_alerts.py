import pytest
import datetime
import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.main import app
from app.core.database import get_db, SessionLocal
from app.models.aqi import AQIReading
from app.services.analytics import (
    get_aqi_trend_analysis,
    compute_rolling_and_anomalies,
    ANOMALY_THRESHOLD_RATIO,
    get_empty_trend_response
)

client = TestClient(app)

@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ============================================================
# 1. TRENDS TESTS
# ============================================================

def test_trend_empty_insufficient_data():
    """Verify honest insufficient-data response for location with 0 history."""
    res = get_empty_trend_response("NonExistentCity", days=30)
    assert res["data_available"] is False
    assert res["trend"] == []
    assert res["summary"]["average_aqi"] == 0.0
    assert res["insight"]["direction"] == "insufficient_data"
    assert "Insufficient" in res["insight"]["headline"]

def test_trend_rolling_average_and_anomaly_math():
    """Verify pandas rolling average and >25% anomaly spike detection math."""
    base_time = datetime.datetime(2026, 8, 1, 12, 0)
    aqi_values = [40, 42, 38, 41, 40, 45, 42, 120, 44]
    timestamps = [base_time + datetime.timedelta(days=i) for i in range(len(aqi_values))]
    
    df = pd.DataFrame({
        "id": range(1, len(aqi_values) + 1),
        "city_name": "TestTrendCity",
        "fetched_at": timestamps,
        "aqi_value": aqi_values
    })

    result_df = compute_rolling_and_anomalies(df, window=7)
    assert "rolling_avg" in result_df.columns
    assert "is_anomaly" in result_df.columns
    assert len(result_df) == 9

    # Index 7 has AQI=120 vs rolling average ~52.6 -> Must be ANOMALY
    assert result_df.loc[7, "is_anomaly"] is True or result_df.loc[7, "is_anomaly"] == True
    # Index 8 is normal 44 -> Must NOT be anomaly
    assert result_df.loc[8, "is_anomaly"] is False or result_df.loc[8, "is_anomaly"] == False

def test_trend_analysis_with_db_records(db_session: Session):
    """Seed test historical records and verify full trend analysis calculations."""
    base_time = datetime.datetime.utcnow() - datetime.timedelta(days=10)
    test_lat = 48.8566
    test_lon = 2.3522
    city = "ParisTest"

    # Clean existing test records
    db_session.query(AQIReading).filter(AQIReading.city_name == city).delete()
    db_session.commit()

    # Insert 5 sequential readings (worsening trajectory: 30 -> 70)
    for i, aqi in enumerate([30, 40, 50, 60, 70]):
        reading = AQIReading(
            city_name=city,
            lat=test_lat,
            lon=test_lon,
            timestamp=(base_time + datetime.timedelta(days=i)).isoformat(),
            aqi_value=aqi,
            category="Moderate" if aqi > 50 else "Good",
            dominant_pollutant="PM2.5",
            pm25=12.0 + (i * 5),
            pm10=20.0 + (i * 6),
            fetched_at=base_time + datetime.timedelta(days=i)
        )
        db_session.add(reading)
    db_session.commit()

    analysis = get_aqi_trend_analysis(db_session, city_name=city, days=30, lat=test_lat, lon=test_lon, health_profile="asthma")

    assert analysis["data_available"] is True
    assert len(analysis["trend"]) == 5
    assert analysis["summary"]["average_aqi"] == 50.0
    assert analysis["summary"]["highest_aqi"] == 70
    assert analysis["summary"]["lowest_aqi"] == 30
    assert analysis["insight"]["direction"] == "worsening"
    assert analysis["insight"]["absolute_change"] == 40.0
    assert analysis["insight"]["percentage_change"] == round(((70 - 30) / 30) * 100, 1)
    assert analysis["insight"]["dominant_driver"] == "PM2.5"
    assert "asthma" in analysis["insight"]["health_meaning"].lower() or "airway" in analysis["insight"]["health_meaning"].lower()

    # Clean up test records
    db_session.query(AQIReading).filter(AQIReading.city_name == city).delete()
    db_session.commit()

def test_trend_endpoint_via_api():
    """Verify GET /api/aqi/trend endpoint with coordinates."""
    response = client.get(
        "/aqi/trend",
        params={"city": "London", "lat": 51.5074, "lon": -0.1278, "days": 7, "health_profile": "elderly"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "trend" in data
    assert "summary" in data
    assert "insight" in data
    assert "data_available" in data

# ============================================================
# 2. COMPARE TESTS
# ============================================================

def test_compare_endpoint_two_locations():
    """Verify POST /agent/compare with 2 locations and coordinate parameters."""
    response = client.post(
        "/agent/compare",
        json={
            "locations": [
                {"name": "London", "lat": 51.5074, "lon": -0.1278, "country": "United Kingdom"},
                {"name": "Pune", "lat": 18.5204, "lon": 73.8567, "country": "India"}
            ],
            "health_profile": "asthma"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "comparative_insight" in data
    assert "cities_data" in data
    assert len(data["cities_data"]) == 2
    assert "pollutant_differences" in data
    assert len(data["pollutant_differences"]) >= 1
    assert "winner_city" in data
    assert "health_interpretation" in data

def test_compare_endpoint_three_locations():
    """Verify POST /agent/compare with 3 locations."""
    response = client.post(
        "/agent/compare",
        json={
            "locations": [
                {"name": "Tokyo", "lat": 35.6895, "lon": 139.6917, "country": "Japan"},
                {"name": "New York", "lat": 40.7128, "lon": -74.0060, "country": "United States"},
                {"name": "Sydney", "lat": -33.8688, "lon": 151.2093, "country": "Australia"}
            ],
            "health_profile": "none"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["cities_data"]) == 3
    assert any(c["city"] == "Tokyo" for c in data["cities_data"])
    assert any(c["city"] == "New York" for c in data["cities_data"])

def test_compare_endpoint_backward_compat_string_cities():
    """Verify POST /agent/compare with legacy string array format."""
    response = client.post(
        "/agent/compare",
        json={
            "cities": ["London", "Pune"],
            "health_profile": "outdoor_worker"
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["cities_data"]) == 2

# ============================================================
# 3. ALERTS TESTS
# ============================================================

def test_alerts_endpoint_threshold_exceeded():
    """Verify GET /alerts triggers active alert when threshold is low (threshold=1)."""
    from app.api.alerts import reset_dismissed_alerts
    reset_dismissed_alerts()
    response = client.get(
        "/alerts",
        params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold": 1, "health_profile": "asthma"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "alerts" in data
    assert len(data["alerts"]) >= 1
    assert "evaluation" in data
    assert data["evaluation"]["alert_state"] == "exceeded"
    assert data["evaluation"]["difference"] >= 0
    assert "health_context" in data["evaluation"]

def test_alerts_endpoint_threshold_healthy():
    """Verify GET /alerts returns healthy state when threshold is very high (threshold=400)."""
    response = client.get(
        "/alerts",
        params={"city": "London", "lat": 51.5074, "lon": -0.1278, "threshold": 400, "health_profile": "none"}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data["alerts"]) == 0
    assert "evaluation" in data
    assert data["evaluation"]["alert_state"] == "healthy"
    assert data["evaluation"]["difference"] < 0

def test_alerts_dismissal_cycle():
    """Verify DELETE /alerts/{id} dynamically dismisses active alert."""
    get_res = client.get(
        "/alerts",
        params={"city": "Tokyo", "lat": 35.6895, "lon": 139.6917, "threshold": 1}
    )
    assert get_res.status_code == 200
    alerts = get_res.json()["alerts"]
    if alerts:
        target_id = alerts[0]["id"]
        del_res = client.delete(f"/alerts/{target_id}")
        assert del_res.status_code == 200
        assert del_res.json()["status"] == "success"

        # Verify it is no longer returned in GET
        verify_res = client.get(
            "/alerts",
            params={"city": "Tokyo", "lat": 35.6895, "lon": 139.6917, "threshold": 1}
        )
        remaining = verify_res.json()["alerts"]
        assert not any(a["id"] == target_id for a in remaining)
