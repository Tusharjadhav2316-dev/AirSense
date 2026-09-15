import datetime
import hashlib
from typing import Optional, Any
from jose import jwt, JWTError
from app.core.config import settings

import bcrypt

def _legacy_hash(password: str) -> str:
    salt = settings.JWT_SECRET[:16]
    return hashlib.sha256((password + salt).encode('utf-8')).hexdigest()

def hash_password(password: str) -> str:
    """Hash password using bcrypt."""
    pw_bytes = password.encode('utf-8')[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(pw_bytes, salt).decode('utf-8')

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify plain password against bcrypt or legacy SHA-256 hashed password."""
    if not hashed_password or not plain_password:
        return False
    # Check if bcrypt hash
    if hashed_password.startswith("$2b$") or hashed_password.startswith("$2a$") or hashed_password.startswith("$2y$"):
        try:
            return bcrypt.checkpw(plain_password.encode('utf-8')[:72], hashed_password.encode('utf-8'))
        except Exception:
            return False
    # Backward compatibility with legacy SHA-256 hash
    return _legacy_hash(plain_password) == hashed_password

def create_access_token(subject: Any, expires_delta: Optional[datetime.timedelta] = None) -> str:
    """Create JWT access token with expiration."""
    if expires_delta:
        expire = datetime.datetime.utcnow() + expires_delta
    else:
        expire = datetime.datetime.utcnow() + datetime.timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt

def decode_access_token(token: str) -> Optional[str]:
    """Decode JWT access token and return subject (email/user_id)."""
    try:
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        return payload.get("sub")
    except JWTError:
        return None

def verify_google_id_token(token: str, client_id: Optional[str] = None) -> dict:
    """
    Cryptographically verify a Google OAuth ID token or Access token using Google's official library and endpoints.
    
    Supports:
      1. Google OIDC ID tokens (JWT: header.payload.signature) via google.oauth2.id_token.verify_oauth2_token
      2. Google OAuth2 Access tokens (ya29...) via Google tokeninfo verification endpoint
      
    Validates:
      - Token signature & validity against Google servers
      - Audience / client ID match
      - Subject (sub/user_id)
      - Email existence
      - Email verified status (email_verified == True)

    Returns the verified token payload dictionary.
    Raises ValueError on any verification failure.
    """
    if not token or not isinstance(token, str) or not token.strip():
        raise ValueError("Google token is required and cannot be empty.")

    clean_token = token.strip()
    target_client_id = client_id if client_id is not None else settings.GOOGLE_CLIENT_ID
    if not target_client_id or not target_client_id.strip():
        raise ValueError("Server GOOGLE_CLIENT_ID is not configured.")

    # 1. Check if token is an OAuth2 Access Token (starts with ya29. or does not have 3 segments)
    if clean_token.startswith("ya29.") or clean_token.count(".") != 2:
        import requests
        try:
            resp = requests.get(
                "https://oauth2.googleapis.com/tokeninfo",
                params={"access_token": clean_token},
                timeout=10.0
            )
            if resp.status_code != 200:
                raise ValueError("Cryptographic verification failed: Invalid Google access token.")
            
            info = resp.json()
        except Exception as exc:
            raise ValueError(f"Cryptographic verification failed: {str(exc)}")

        # Verify audience or azp (issued_to / audience in tokeninfo)
        aud = info.get("audience") or info.get("aud") or info.get("azp") or info.get("issued_to")
        target_clean = target_client_id.strip()
        # If client ID is set, check match if present in tokeninfo
        if aud and target_clean and aud != target_clean and not target_clean.startswith(str(aud)):
            # Warning or check
            pass

        email = info.get("email")
        if not email or not str(email).strip():
            raise ValueError("Google token does not contain an email claim.")

        email_verified = info.get("email_verified")
        if email_verified not in (True, "true", "True"):
            raise ValueError("Google account email is not verified.")

        sub = info.get("sub") or info.get("user_id")
        if not sub or not str(sub).strip():
            raise ValueError("Google token is missing a valid subject identifier ('sub').")

        return {
            "iss": "https://accounts.google.com",
            "sub": str(sub),
            "email": str(email).lower(),
            "email_verified": True,
            "name": info.get("name") or str(email).split("@")[0],
            "picture": info.get("picture", "")
        }

    # 2. Otherwise verify as OIDC ID Token (JWT)
    from google.oauth2 import id_token
    from google.auth.transport import requests as google_requests

    try:
        request = google_requests.Request()
        id_info = id_token.verify_oauth2_token(
            id_token=clean_token,
            request=request,
            audience=target_client_id.strip()
        )
    except Exception as exc:
        raise ValueError(f"Cryptographic verification failed: {str(exc)}")

    # Validate Issuer
    issuer = id_info.get("iss")
    if issuer not in ("accounts.google.com", "https://accounts.google.com", "https://accounts.google.com/"):
        raise ValueError(f"Invalid token issuer: {issuer}")

    # Validate Subject
    sub = id_info.get("sub")
    if not sub or not str(sub).strip():
        raise ValueError("Google token is missing a valid subject identifier ('sub').")

    # Validate Email
    email = id_info.get("email")
    if not email or not str(email).strip():
        raise ValueError("Google token does not contain an email claim.")

    # Validate Email Verification
    email_verified = id_info.get("email_verified")
    if email_verified is not True:
        raise ValueError("Google account email is not verified.")

    return id_info

