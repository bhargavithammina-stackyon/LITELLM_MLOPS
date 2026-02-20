"""
Authentication module for API security.
Provides token-based authentication for the prediction endpoint.
"""

import os
from datetime import datetime
from typing import Optional
from fastapi import HTTPException, status, Security, Header
from pydantic import BaseModel
from dotenv import load_dotenv
from functools import lru_cache

# Load environment variables from .env file
load_dotenv()


# ========================
# Configuration
# ========================

def load_api_keys_from_env() -> dict:
    """
    Load API keys from environment variable.
    Format: API_KEYS=key1:user1:predict:predict_batch,key2:user2:predict

    Returns:
        Dictionary with API keys and their metadata
    """
    api_keys_env = os.getenv("API_KEYS", "")

    if not api_keys_env:
        # Fallback to default test keys
        return {
            "test-key-12345": {
                "name": "Test User",
                "permissions": ["predict", "predict_batch"],
                "active": True
            },
            "demo-key-67890": {
                "name": "Demo User",
                "permissions": ["predict"],
                "active": True
            }
        }

    api_keys = {}
    for pair in api_keys_env.split(","):
        if not pair.strip():
            continue

        parts = [p.strip() for p in pair.split(":")]
        if len(parts) < 2:
            continue

        key = parts[0]
        name = parts[1]
        permissions = parts[2:] if len(parts) > 2 else ["predict"]

        api_keys[key] = {
            "name": name,
            "permissions": permissions,
            "active": True
        }

    return api_keys


# Load API keys from environment
API_KEYS = load_api_keys_from_env()

# Token expiration time (in hours)
TOKEN_EXPIRATION_HOURS = 24

# Rate limiting configuration (requests per minute)
RATE_LIMIT_STANDARD = "60/minute"  # Standard API key
RATE_LIMIT_PREMIUM = "300/minute"  # Premium API key
RATE_LIMIT_DEMO = "10/minute"  # Demo/Limited API key


# ========================
# Pydantic Models
# ========================

class APIKey(BaseModel):
    """API Key request model."""
    api_key: str


class TokenResponse(BaseModel):
    """Token response model."""
    access_token: str
    token_type: str
    expires_in: int


class AuthorizedUser(BaseModel):
    """Authorized user model."""
    api_key: str
    name: str
    permissions: list[str]
    active: bool


# ========================
# Authentication Functions
# ========================

def validate_api_key(api_key: str) -> Optional[AuthorizedUser]:
    """
    Validate API key and return authorized user.

    Args:
        api_key: API key to validate

    Returns:
        AuthorizedUser if valid, None otherwise
    """
    if api_key not in API_KEYS:
        return None

    key_data = API_KEYS[api_key]

    if not key_data["active"]:
        return None

    return AuthorizedUser(
        api_key=api_key,
        name=key_data["name"],
        permissions=key_data["permissions"],
        active=key_data["active"]
    )


def check_permission(user: AuthorizedUser, required_permission: str) -> bool:
    """
    Check if user has required permission.

    Args:
        user: AuthorizedUser object
        required_permission: Permission to check

    Returns:
        True if user has permission, False otherwise
    """
    return required_permission in user.permissions


def raise_unauthorized():
    """Raise 401 Unauthorized exception."""
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing API key",
        headers={"WWW-Authenticate": "Bearer"},
    )


def raise_forbidden():
    """Raise 403 Forbidden exception."""
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="User does not have required permissions"
    )


# ========================
# Dependency Injection
# ========================

async def get_api_key_from_header(
    x_api_key: Optional[str] = Header(None)
) -> AuthorizedUser:
    """
    Extract and validate API key from X-API-KEY header.

    Usage:
        curl -H "X-API-KEY: your-api-key" http://localhost:8000/predict

    Args:
        x_api_key: API key from X-API-KEY header

    Returns:
        AuthorizedUser if valid

    Raises:
        HTTPException: If API key is missing or invalid
    """
    if not x_api_key:
        raise_unauthorized()

    user = validate_api_key(x_api_key)
    if not user:
        raise_unauthorized()

    return user


def get_rate_limit_for_user(user: AuthorizedUser) -> str:
    """
    Get rate limit string for authenticated user.

    Rate limits are based on API key tier:
    - demo-key-* : 10 requests/minute
    - standard: 60 requests/minute
    - premium: 300 requests/minute

    Args:
        user: AuthorizedUser object

    Returns:
        Rate limit string for slowapi (e.g., "60/minute")
    """
    api_key = user.api_key

    # Demo keys get lower limit
    if "demo" in api_key.lower() or api_key.startswith("demo-"):
        return RATE_LIMIT_DEMO

    # Premium keys get higher limit
    if "premium" in api_key.lower() or api_key.startswith("premium-"):
        return RATE_LIMIT_PREMIUM

    # Default standard limit
    return RATE_LIMIT_STANDARD


def get_rate_limit_key(user: AuthorizedUser) -> str:
    """
    Generate a unique rate limit key per API key.
    This ensures each API key has its own rate limit counter.

    Args:
        user: AuthorizedUser object

    Returns:
        Unique key for rate limiting (the API key itself)
    """
    return user.api_key


async def get_api_key_from_query(api_key: Optional[str] = None) -> AuthorizedUser:
    """
    Extract and validate API key from query parameter.

    Usage:
        curl http://localhost:8000/predict?api_key=your-api-key

    Args:
        api_key: API key from query parameter

    Returns:
        AuthorizedUser if valid

    Raises:
        HTTPException: If API key is missing or invalid
    """
    if not api_key:
        raise_unauthorized()

    user = validate_api_key(api_key)
    if not user:
        raise_unauthorized()

    return user


# ========================
# Management Functions
# ========================

def add_api_key(
    api_key: str,
    name: str,
    permissions: list[str],
    active: bool = True
) -> dict:
    """
    Add new API key (admin function).

    Args:
        api_key: The API key
        name: User/application name
        permissions: List of permissions
        active: Whether key is active

    Returns:
        Created key data
    """
    if api_key in API_KEYS:
        raise ValueError(f"API key '{api_key}' already exists")

    API_KEYS[api_key] = {
        "name": name,
        "permissions": permissions,
        "active": active
    }

    return {
        "api_key": api_key,
        "name": name,
        "permissions": permissions,
        "active": active,
        "created_at": datetime.now().isoformat()
    }


def revoke_api_key(api_key: str) -> dict:
    """
    Revoke API key (admin function).

    Args:
        api_key: The API key to revoke

    Returns:
        Revoked key data
    """
    if api_key not in API_KEYS:
        raise ValueError(f"API key '{api_key}' not found")

    API_KEYS[api_key]["active"] = False

    return {
        "api_key": api_key,
        "status": "revoked",
        "revoked_at": datetime.now().isoformat()
    }


def list_api_keys() -> list[dict]:
    """
    List all API keys (admin function - returns masked keys).

    Returns:
        List of API keys (without sensitive info)
    """
    return [
        {
            "api_key": key[:8] + "*" * max(0, len(key) - 8),
            "name": data["name"],
            "permissions": data["permissions"],
            "active": data["active"]
        }
        for key, data in API_KEYS.items()
    ]

