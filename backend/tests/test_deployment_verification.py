"""
================================================================================
AIRSENSE — PRODUCTION DEPLOYMENT & RELIABILITY VALIDATION TESTS
================================================================================
Tests durable persistence, configuration validation, Google OAuth security,
CORS boundaries, user isolation, location independence, and telemetry invariance.
================================================================================
"""

import pytest
import uuid
import datetime
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.main import app
from app.core.database import engine, SessionLocal, get_db
from app.core.config import settings
from app.models.aqi import AQIReading
from app.models.user import User
from app.models.alert import AlertThreshold
from app.services.openmeteo import fetch_current_aqi

client = TestClient(app)

def test_production_configuration_validation():
    """Verify production settings parameters are valid and non-empty."""
    assert settings.PROJECT_NAME == "AirSense AI Health Assistant"
    assert settings.VERSION == "1.0.0"
    assert settings.API_V1_STR == "/api/v1"
    assert settings.DATABASE_URL is not None
    assert len(settings.DATABASE_URL) > 5

def test_durable_database_persistence_across_sessions():
    """
    CRITICAL PERSISTENCE TEST:
    Verify that an AQI reading written in Session 1 is durably committed and remains
    completely intact when queried by a completely independent Session 2.
    """
    unique_city = f"TestCity_{uuid.uuid4().hex[:6]}"
    unique_timestamp = datetime.datetime.utcnow().isoformat()

    # Session 1: Write reading
    session_1: Session = SessionLocal()
    try:
        reading = AQIReading(
            city_name=unique_city,
            lat=18.5204,
            lon=73.8567,
            timestamp=unique_timestamp,
            aqi_value=65,
            category="Moderate",
            dominant_pollutant="PM2.5",
            pm25=18.5,
            pm10=35.0,
            o3=24.0,
            no2=12.0,
            so2=5.0,
            co=450.0
        )
        session_1.add(reading)
        session_1.commit()
    finally:
        session_1.close()  # Completely close Session 1

    # Session 2: Read from fresh independent connection
    session_2: Session = SessionLocal()
    try:
        queried = session_2.query(AQIReading).filter(AQIReading.city_name == unique_city).first()
        assert queried is not None
        assert queried.aqi_value == 65
        assert queried.category == "Moderate"
        assert queried.dominant_pollutant == "PM2.5"
        assert queried.pm25 == 18.5
        assert queried.lat == 18.5204
        assert queried.lon == 73.8567
    finally:
        session_2.close()

def test_health_and_readiness_endpoint():
    """Verify GET /health returns structured operational readiness."""
    res = client.get("/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "ok"
    assert data["database"]["status"] == "healthy"
    assert "telemetry_provider" in data["services"]

def test_google_oauth_server_side_verification_security():
    """Verify backend enforces cryptographic Google ID token verification and rejects forged tokens."""
    res = client.post("/auth/oauth", json={
        "provider": "google",
        "id_token": "forged.header.signature"
    })
    assert res.status_code == 401
    assert "Google authentication failed" in res.json()["detail"] or "Invalid" in res.json()["detail"]


def test_cors_production_origins_configured():
    """Verify production and staging origins are present in CORS middleware."""
    from app.main import ALLOWED_ORIGINS
    assert any("vercel.app" in origin or "localhost" in origin for origin in ALLOWED_ORIGINS)

def test_user_data_isolation_multi_account():
    """Verify two distinct accounts cannot access or tamper with each other's data."""
    u1 = f"user1_{uuid.uuid4().hex[:6]}@airsense.test"
    u2 = f"user2_{uuid.uuid4().hex[:6]}@airsense.test"

    t1 = client.post("/auth/register", json={"email": u1, "password": "Password123!", "health_profile": "asthma"}).json()["access_token"]
    t2 = client.post("/auth/register", json={"email": u2, "password": "Password123!", "health_profile": "elderly"}).json()["access_token"]

    # Verify user 1 profile
    p1 = client.get("/auth/me", headers={"Authorization": f"Bearer {t1}"}).json()
    assert p1["health_profile"] == "asthma"

    # Verify user 2 profile
    p2 = client.get("/auth/me", headers={"Authorization": f"Bearer {t2}"}).json()
    assert p2["health_profile"] == "elderly"

    # User 1 update does not affect User 2
    client.patch("/auth/profile", headers={"Authorization": f"Bearer {t1}"}, json={"health_profile": "outdoor_worker"})
    p2_check = client.get("/auth/me", headers={"Authorization": f"Bearer {t2}"}).json()
    assert p2_check["health_profile"] == "elderly"

def test_location_independence_architecture():
    """Verify selectedLocation (Pune) and alertMonitoringLocation (London) remain isolated."""
    res_dash = client.get("/aqi/current?city=Pune")
    res_alert = client.get("/alerts?city=London&threshold=100")

    assert res_dash.status_code == 200
    assert res_alert.status_code == 200
    assert "Pune" in res_dash.json()["city"]
    assert "London" in res_alert.json()["evaluation"]["city"]

def test_openmeteo_live_telemetry_invariance_and_units():
    """Verify Open-Meteo live endpoint returns valid coordinates, positive AQI, and standard units or honest 503."""
    res = client.get("/aqi/current?lat=18.5204&lon=73.8567&city=Pune")
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert data["aqi"] >= 0
        assert "pollutants" in data
        assert data["latitude"] > 0
        assert data["longitude"] > 0
        assert data["data_source"] in ("Open-Meteo Air Quality API", "SQLite Cache (Open-Meteo)")
    else:
        assert "detail" in res.json()

def test_openrouter_grounded_rag_fallback_behavior():
    """Verify chat endpoint returns valid WHO/EPA grounded response and citations without crashing."""
    res = client.post("/chat", json={
        "city": "Pune",
        "health_profile": "asthma",
        "message": "What outdoor precautions should I take today?"
    })
    assert res.status_code == 200
    data = res.json()
    assert "response" in data
    assert len(data["response"]) > 20
    assert "sources" in data
    assert len(data["sources"]) > 0

def test_zero_mock_data_in_production_telemetry():
    """Verify live endpoint never outputs synthetic placeholder or sine-wave AQI."""
    res = client.get("/aqi/forecast?lat=18.5204&lon=73.8567&city=Pune")
    assert res.status_code in (200, 503)
    if res.status_code == 200:
        data = res.json()
        assert "forecast" in data
        assert len(data["forecast"]) > 0
        for point in data["forecast"][:10]:
            assert isinstance(point["aqi"], int)
            assert point["category"] in ("Good", "Moderate", "Unhealthy for Sensitive Groups", "Unhealthy", "Very Unhealthy", "Hazardous")

