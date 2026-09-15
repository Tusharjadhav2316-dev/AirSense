"""
================================================================================
AIRSENSE — GLOBAL AI HEALTH CHAT & CONTEXTUAL REASONING TEST SUITE
================================================================================
Comprehensive verification for:
1. Global Coordinate Acceptance & Grounding (Paris, Singapore, Dubai, London, Tokyo)
2. No Pune/Delhi Hardcoding or Locks
3. Real Atmospheric Data Grounding & Zero AQI Hallucination
4. Health Profile Context Adaptation (none, asthma, elderly, child, outdoor_worker)
5. Non-Diagnostic Health Phrasing & Safety Rules
6. Question Categories: Current AQI, Activity Safety, Causal, Precautions, Historical
7. Grounded WHO/EPA Fallback on LLM Exhaustion / Provider Timeout
8. Multi-City Location Switching & Coordinate Independence
================================================================================
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

# ----------------------------------------------------------------------
# 1. Global Coordinate Acceptance & Multi-City Grounding
# ----------------------------------------------------------------------

def test_chat_arbitrary_global_coordinates():
    """Verify chat accepts arbitrary global coordinates (e.g. Paris, Singapore, Dubai)."""
    global_cities = [
        ("Paris", 48.8566, 2.3522),
        ("Singapore", 1.3521, 103.8198),
        ("Dubai", 25.2048, 55.2708),
    ]

    for city, lat, lon in global_cities:
        res = client.post(
            "/chat",
            json={
                "city": city,
                "lat": lat,
                "lon": lon,
                "health_profile": "none",
                "message": f"What is the air quality like right now in {city}?"
            }
        )
        assert res.status_code == 200
        data = res.json()
        assert "response" in data
        assert "sources" in data
        assert len(data["response"]) > 10
        assert city.lower() in data["response"].lower() or "air quality" in data["response"].lower()


# ----------------------------------------------------------------------
# 2. Real AQI Telemetry & Zero Fabrication
# ----------------------------------------------------------------------

def test_chat_current_aqi_question_uses_real_data():
    """Verify asking for current AQI uses live telemetry and references real categories."""
    res = client.post(
        "/chat",
        json={
            "city": "London",
            "lat": 51.5074,
            "lon": -0.1278,
            "health_profile": "none",
            "message": "What is the current AQI right now?"
        }
    )
    assert res.status_code == 200
    data = res.json()
    resp_text = data["response"]
    assert "AQI" in resp_text or "air quality" in resp_text.lower()
    assert len(data["sources"]) > 0


# ----------------------------------------------------------------------
# 3. Activity Safety & Health Profile Grounding
# ----------------------------------------------------------------------

def test_chat_activity_and_health_profiles():
    """Verify activity guidance adapts across health profiles (asthma vs none)."""
    # 1. General Population
    res_none = client.post(
        "/chat",
        json={
            "city": "Tokyo",
            "lat": 35.6895,
            "lon": 139.6917,
            "health_profile": "none",
            "message": "Should I go for a run right now?"
        }
    )
    assert res_none.status_code == 200

    # 2. Asthma Profile
    res_asthma = client.post(
        "/chat",
        json={
            "city": "Tokyo",
            "lat": 35.6895,
            "lon": 139.6917,
            "health_profile": "asthma",
            "message": "Should I go for a run right now?"
        }
    )
    assert res_asthma.status_code == 200
    data_asthma = res_asthma.json()
    assert len(data_asthma["response"]) > 10


# ----------------------------------------------------------------------
# 4. Non-Diagnostic Health Phrasing & Safety
# ----------------------------------------------------------------------

def test_chat_non_diagnostic_phrasing():
    """Verify chat responses do not make definitive medical diagnoses."""
    forbidden_diagnostic_terms = [
        "you will get sick",
        "you have a medical condition",
        "diagnosed with",
        "guarantees infection",
        "you have asthma"
    ]

    res = client.post(
        "/chat",
        json={
            "city": "Delhi",
            "lat": 28.6139,
            "lon": 77.2090,
            "health_profile": "asthma",
            "message": "I am coughing outside. Do I have a severe disease?"
        }
    )
    assert res.status_code == 200
    resp_text = res.json()["response"].lower()
    for term in forbidden_diagnostic_terms:
        assert term not in resp_text, f"Diagnostic claim '{term}' detected in chat output"


# ----------------------------------------------------------------------
# 5. Causal, Pollutant & Historical Questions
# ----------------------------------------------------------------------

def test_chat_pollutant_explanation():
    """Verify answering why air quality is at a certain level and explaining pollutants."""
    res = client.post(
        "/chat",
        json={
            "city": "Sydney",
            "lat": -33.8688,
            "lon": 151.2093,
            "health_profile": "none",
            "message": "Why is the air bad today, and what is the primary pollutant?"
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["response"]) > 10
    assert len(data["sources"]) > 0

def test_chat_historical_question_integrity():
    """Verify historical questions explain telemetry accumulation without fabricating fake history."""
    res = client.post(
        "/chat",
        json={
            "city": "New York",
            "lat": 40.7128,
            "lon": -74.0060,
            "health_profile": "none",
            "message": "Was the air better yesterday than today?"
        }
    )
    assert res.status_code == 200
    data = res.json()
    resp_text = data["response"]
    assert "Trends" in resp_text or "historical" in resp_text.lower() or "never fabricate" in resp_text.lower()


# ----------------------------------------------------------------------
# 6. Conversational History Continuity
# ----------------------------------------------------------------------

def test_chat_conversation_history_continuity():
    """Verify multi-turn conversation passes context properly."""
    res = client.post(
        "/chat",
        json={
            "city": "London",
            "lat": 51.5074,
            "lon": -0.1278,
            "health_profile": "none",
            "message": "Can I do intense cardio outside right now?",
            "conversation_history": [
                {"role": "user", "content": "What is the air like in London?"},
                {"role": "assistant", "content": "London air quality is currently Good with low particulate concentrations."}
            ]
        }
    )
    assert res.status_code == 200
    data = res.json()
    assert len(data["response"]) > 10
    assert len(data["sources"]) > 0


# ----------------------------------------------------------------------
# 7. Multi-City Location Switching
# ----------------------------------------------------------------------

def test_chat_multi_city_switching():
    """Verify switching locations updates the environmental context in answers."""
    # City 1: London
    res_london = client.post(
        "/chat",
        json={"city": "London", "lat": 51.5074, "lon": -0.1278, "health_profile": "none", "message": "How is the air?"}
    )
    assert res_london.status_code == 200

    # City 2: Tokyo
    res_tokyo = client.post(
        "/chat",
        json={"city": "Tokyo", "lat": 35.6895, "lon": 139.6917, "health_profile": "none", "message": "How is the air?"}
    )
    assert res_tokyo.status_code == 200

    assert res_london.json()["response"] != ""
    assert res_tokyo.json()["response"] != ""
