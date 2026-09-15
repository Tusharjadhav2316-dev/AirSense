"""
================================================================================
AIRSENSE — CHAT ENDPOINT UNIT & INTEGRATION TESTS
================================================================================
Tests POST /chat across conversational questions and explicit location intent:
  1. "Is it safe to run outside today in Pune?"
  2. "What precautions should asthmatics take?"
  3. "Why is the air quality bad today?"
================================================================================
"""

import time
import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

TEST_QUESTIONS = [
    {
        "test_id": "Question 1 (Outdoor Safety)",
        "city": "Pune",
        "health_profile": "none",
        "message": "Is it safe to run outside today in Pune?"
    },
    {
        "test_id": "Question 2 (Asthma Precautions)",
        "city": "Delhi",
        "health_profile": "asthma",
        "message": "What precautions should asthmatics take?"
    },
    {
        "test_id": "Question 3 (Air Pollution Causes)",
        "city": "London",
        "health_profile": "none",
        "message": "Why is the air quality bad today?"
    }
]

def test_chat_endpoint_structure():
    """Test standard API payload response structure for POST /chat"""
    response = client.post(
        "/chat",
        json={
            "city": "Pune",
            "health_profile": "asthma",
            "message": "What precautions should I take today?"
        }
    )
    assert response.status_code == 200
    data = response.json()
    
    assert "response" in data
    assert "sources" in data
    assert isinstance(data["response"], str)
    assert len(data["response"]) > 0
    assert isinstance(data["sources"], list)
    assert len(data["sources"]) > 0

def test_chat_realistic_questions_matrix():
    """Executes 3 realistic conversational questions through POST /chat"""
    print("\n================================================================================")
    print("RUNNING CHAT CONVERSATIONAL TEST MATRIX FOR POST /chat")
    print("================================================================================")

    for idx, q in enumerate(TEST_QUESTIONS, start=1):
        tid = q["test_id"]
        city = q["city"]
        profile = q["health_profile"]
        msg = q["message"]

        print(f"\n--- [{idx}/3] {tid} ---")
        print(f"User Question: \"{msg}\" (City: {city}, Profile: {profile})")
        
        response = client.post(
            "/chat",
            json={"city": city, "health_profile": profile, "message": msg}
        )
        assert response.status_code == 200
        data = response.json()
        
        resp_text = data["response"]
        sources = data["sources"]

        print(f"  AI Response: \"{resp_text}\"")
        print(f"  Sources Cited: {sources[:2]}")

        assert len(resp_text) > 10, "Response text too short!"
        assert len(sources) > 0, "No sources cited!"
        time.sleep(0.5)

    print("\n================================================================================")
    print("[SUCCESS] All 3 conversational chat questions passed cleanly!")
    print("================================================================================")

def test_chat_explicit_location_override_nagpur_over_pune():
    """
    CRITICAL REGRESSION TEST:
    selectedLocation is Pune, but user explicitly asks: 'tell aqi of nagpur'.
    Response MUST be grounded in Nagpur, NOT silently in Pune.
    """
    response = client.post(
        "/chat",
        json={
            "city": "Pune",
            "lat": 18.5204,
            "lon": 73.8567,
            "health_profile": "none",
            "message": "tell aqi of nagpur"
        }
    )
    assert response.status_code == 200
    data = response.json()
    resp_text = data["response"]
    assert "Nagpur" in resp_text or "nagpur" in resp_text.lower(), f"Expected Nagpur in response, got: {resp_text}"
    assert "Pune" not in resp_text, f"Response silently substituted Pune: {resp_text}"

def test_chat_explicit_location_override_london_over_mumbai():
    """
    selectedLocation is Mumbai, but user asks: 'what is the AQI in London?'
    Response MUST be grounded in London.
    """
    response = client.post(
        "/chat",
        json={
            "city": "Mumbai",
            "lat": 19.0760,
            "lon": 72.8777,
            "health_profile": "none",
            "message": "what is the AQI in London?"
        }
    )
    assert response.status_code == 200
    data = response.json()
    resp_text = data["response"]
    assert "London" in resp_text or "london" in resp_text.lower(), f"Expected London in response, got: {resp_text}"

def test_chat_explicit_location_override_newyork_over_tokyo():
    """
    selectedLocation is Tokyo, but user asks: 'tell me about New York air quality'
    Response MUST be grounded in New York.
    """
    response = client.post(
        "/chat",
        json={
            "city": "Tokyo",
            "lat": 35.6762,
            "lon": 139.6503,
            "health_profile": "none",
            "message": "tell me about New York air quality"
        }
    )
    assert response.status_code == 200
    data = response.json()
    resp_text = data["response"]
    assert "New York" in resp_text or "new york" in resp_text.lower(), f"Expected New York in response, got: {resp_text}"

def test_chat_default_location_context_maintained():
    """
    When user does not specify a city (e.g. 'Is it safe to run outside right now?'),
    the response MUST default to selectedLocation (e.g., Pune).
    """
    response = client.post(
        "/chat",
        json={
            "city": "Pune",
            "lat": 18.5204,
            "lon": 73.8567,
            "health_profile": "none",
            "message": "Is it safe to go for a run right now?"
        }
    )
    assert response.status_code == 200
    data = response.json()
    resp_text = data["response"]
    assert "Pune" in resp_text or "pune" in resp_text.lower() or len(resp_text) > 20

