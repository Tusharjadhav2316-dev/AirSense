import time
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.user import User

client = TestClient(app)

def test_01_email_password_registration():
    """TEST 9: Email/password registration still works."""
    test_email = f"reg_user_{int(time.time()*1000)}@example.com"
    res = client.post(
        "/auth/register",
        json={
            "email": test_email,
            "password": "strongPassword123!",
            "health_profile": "asthma",
            "home_location": "Pune"
        }
    )
    assert res.status_code == 201, f"Register failed: {res.text}"
    data = res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
    assert data["user"]["email"] == test_email
    assert data["user"]["health_profile"] == "asthma"
    assert data["user"]["home_location"] == "Pune"

def test_02_duplicate_registration_rejected():
    """Duplicate registration with same email must fail with 400."""
    test_email = f"dup_user_{int(time.time()*1000)}@example.com"
    res1 = client.post(
        "/auth/register",
        json={"email": test_email, "password": "pass123456", "health_profile": "none", "home_location": "Pune"}
    )
    assert res1.status_code == 201

    res2 = client.post(
        "/auth/register",
        json={"email": test_email, "password": "pass123456", "health_profile": "none", "home_location": "Pune"}
    )
    assert res2.status_code == 400
    assert "already exists" in res2.json()["detail"].lower()

def test_03_email_password_login():
    """TEST 10: Email/password login still works with bcrypt verification."""
    test_email = f"login_user_{int(time.time()*1000)}@example.com"
    test_pass = "secureLoginPass123"

    # Register first
    client.post(
        "/auth/register",
        json={"email": test_email, "password": test_pass, "health_profile": "elderly", "home_location": "Delhi"}
    )

    # Wrong password -> 401
    bad_res = client.post("/auth/login", json={"email": test_email, "password": "wrongPassword!"})
    assert bad_res.status_code == 401

    # Correct password -> 200 + token
    good_res = client.post("/auth/login", json={"email": test_email, "password": test_pass})
    assert good_res.status_code == 200
    data = good_res.json()
    assert "access_token" in data
    assert data["user"]["email"] == test_email

def test_04_get_current_user_me():
    """TEST 11: GET /auth/me works with valid AirSense JWT."""
    test_email = f"me_user_{int(time.time()*1000)}@example.com"
    reg_res = client.post(
        "/auth/register",
        json={"email": test_email, "password": "password123", "health_profile": "child", "home_location": "London"}
    )
    token = reg_res.json()["access_token"]

    me_res = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_res.status_code == 200
    me_data = me_res.json()
    assert me_data["email"] == test_email
    assert me_data["health_profile"] == "child"
    assert me_data["home_location"] == "London"

def test_05_invalid_jwt_rejected():
    """TEST 12: Invalid AirSense JWT is rejected with 401."""
    res1 = client.get("/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    assert res1.status_code == 401

    res2 = client.get("/auth/me")
    assert res2.status_code == 401

def test_06_google_oauth_valid_token(monkeypatch):
    """TEST 1: Valid Google ID token -> successful authentication and AirSense JWT."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    fake_email = f"google_verified_{int(time.time()*1000)}@gmail.com"
    fake_sub = f"google-sub-{int(time.time()*1000)}"

    def mock_verify(token, client_id=None):
        assert token == "valid-id-token"
        assert client_id == "test-client-id.apps.googleusercontent.com"
        return {
            "iss": "https://accounts.google.com",
            "sub": fake_sub,
            "email": fake_email,
            "email_verified": True,
            "aud": "test-client-id.apps.googleusercontent.com",
        }

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post(
        "/auth/oauth",
        json={
            "provider": "google",
            "id_token": "valid-id-token",
            "health_profile": "asthma",
            "home_location": "Mumbai"
        }
    )
    assert res.status_code == 200, f"Failed: {res.text}"
    data = res.json()
    assert "access_token" in data
    assert data["user"]["email"] == fake_email
    assert data["user"]["health_profile"] == "asthma"
    assert data["user"]["home_location"] == "Mumbai"

def test_07_google_oauth_invalid_token(monkeypatch):
    """TEST 2: Invalid Google token -> 401, no JWT."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    def mock_verify(token, client_id=None):
        raise ValueError("Cryptographic verification failed: Bad signature")

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post("/auth/oauth", json={"provider": "google", "id_token": "forged-token"})
    assert res.status_code == 401
    assert "Google authentication failed" in res.json()["detail"]

def test_08_google_oauth_expired_token(monkeypatch):
    """TEST 3: Expired Google token -> 401."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    def mock_verify(token, client_id=None):
        raise ValueError("Cryptographic verification failed: Token has expired")

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post("/auth/oauth", json={"provider": "google", "id_token": "expired-token"})
    assert res.status_code == 401

def test_09_google_oauth_wrong_audience(monkeypatch):
    """TEST 4: Wrong audience -> 401."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "expected-client-id.apps.googleusercontent.com")

    def mock_verify(token, client_id=None):
        raise ValueError("Token audience does not match expected client_id")

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post("/auth/oauth", json={"provider": "google", "id_token": "wrong-aud-token"})
    assert res.status_code == 401

def test_10_google_oauth_wrong_issuer(monkeypatch):
    """TEST 5: Wrong issuer -> 401."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    def mock_verify(token, client_id=None):
        raise ValueError("Invalid token issuer: https://fake-auth-provider.com")

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post("/auth/oauth", json={"provider": "google", "id_token": "wrong-iss-token"})
    assert res.status_code == 401

def test_11_google_oauth_unverified_email(monkeypatch):
    """TEST 6: email_verified=False -> 401."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    def mock_verify(token, client_id=None):
        raise ValueError("Google account email is not verified.")

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post("/auth/oauth", json={"provider": "google", "id_token": "unverified-email-token"})
    assert res.status_code == 401

def test_12_google_oauth_missing_sub(monkeypatch):
    """TEST 7: Missing sub -> 401."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    def mock_verify(token, client_id=None):
        raise ValueError("Google token is missing a valid subject identifier ('sub').")

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post("/auth/oauth", json={"provider": "google", "id_token": "missing-sub-token"})
    assert res.status_code == 401

def test_13_google_oauth_frontend_email_tampering_ignored(monkeypatch):
    """TEST 8: Frontend-supplied email differs from verified token email -> verified email wins."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    real_verified_email = f"real_google_{int(time.time()*1000)}@gmail.com"
    attacker_email = "victim@target.com"
    real_sub = f"google-sub-{int(time.time()*1000)}"

    def mock_verify(token, client_id=None):
        return {
            "iss": "https://accounts.google.com",
            "sub": real_sub,
            "email": real_verified_email,
            "email_verified": True,
            "aud": "test-client-id.apps.googleusercontent.com",
        }

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    res = client.post(
        "/auth/oauth",
        json={
            "provider": "google",
            "id_token": "valid-token",
            "email": attacker_email # attacker tries to claim victim@target.com
        }
    )
    assert res.status_code == 200
    data = res.json()
    # Verified email from Google ID token MUST win
    assert data["user"]["email"] == real_verified_email
    assert data["user"]["email"] != attacker_email

def test_14_google_oauth_no_user_created_on_failure(monkeypatch):
    """TEST 14: Google OAuth does not create a user when token verification fails."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    def mock_verify_fail(token, client_id=None):
        raise ValueError("Cryptographic verification failed")

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify_fail)

    unverified_email = f"should_not_exist_{int(time.time()*1000)}@example.com"
    res = client.post(
        "/auth/oauth",
        json={"provider": "google", "id_token": "fake-token", "email": unverified_email}
    )
    assert res.status_code == 401

    # Check database directly — user MUST NOT exist
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == unverified_email).first()
        assert user is None
    finally:
        db.close()

def test_15_apple_oauth_rejected():
    """Unverified Apple OAuth must be rejected and not issue an authenticated JWT."""
    res = client.post(
        "/auth/oauth",
        json={"provider": "apple", "id_token": "apple-token", "email": "appleuser@icloud.com"}
    )
    assert res.status_code == 400
    assert "Apple Sign-In is not currently configured" in res.json()["detail"]

def test_16_account_linking_by_email(monkeypatch):
    """If user registered with email/password, logging in with same verified Google email links the account."""
    from app.core.config import settings
    monkeypatch.setattr(settings, "GOOGLE_CLIENT_ID", "test-client-id.apps.googleusercontent.com")

    shared_email = f"shared_account_{int(time.time()*1000)}@gmail.com"
    google_sub = f"sub-link-{int(time.time()*1000)}"

    # 1. Register with email/password
    reg_res = client.post(
        "/auth/register",
        json={"email": shared_email, "password": "initialPassword123", "health_profile": "none", "home_location": "Pune"}
    )
    assert reg_res.status_code == 201
    initial_user_id = reg_res.json()["user"]["id"]

    # 2. Login via Google OAuth with same verified email
    def mock_verify(token, client_id=None):
        return {
            "iss": "https://accounts.google.com",
            "sub": google_sub,
            "email": shared_email,
            "email_verified": True,
            "aud": "test-client-id.apps.googleusercontent.com",
        }

    monkeypatch.setattr("app.api.auth.verify_google_id_token", mock_verify)

    oauth_res = client.post(
        "/auth/oauth",
        json={"provider": "google", "id_token": "valid-token"}
    )
    assert oauth_res.status_code == 200
    assert oauth_res.json()["user"]["id"] == initial_user_id

    # Verify google_sub was linked in database
    db = SessionLocal()
    try:
        linked_user = db.query(User).filter(User.id == initial_user_id).first()
        assert linked_user.google_sub == google_sub
    finally:
        db.close()

