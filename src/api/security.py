import logging
import os
import secrets

from fastapi import Depends, HTTPException, Security
from fastapi.security import APIKeyHeader

log = logging.getLogger("churn_api")



ROLE_LEVEL = {"viewer": 1, "analyst": 2, "admin": 3}
DEV_KEYS = "dev-viewer-key:viewer,dev-analyst-key:analyst,dev-admin-key:admin"

api_key_header = APIKeyHeader(
    name="X-API-Key", 
    auto_error=False, 
    description="API key. Development keys are listed in the README."
)

_warned = False


def load_keys() -> dict:
    """Read keys from API_KEYS ('key1:admin,key2:viewer'). Production with no keys set refuses everyone."""
    
    global _warned
    raw = os.getenv("API_KEYS", "").strip()

    if not raw:
        if os.getenv("APP_ENV", "development") == "production":
            return {}
        
        if not _warned:
            log.warning("API_KEYS is not set: using the PUBLIC development keys. Never do this on a shared server.")
            _warned = True

        raw = DEV_KEYS
    
    keys = {}
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        key, _, role = item.rpartition(":")
        if not key or role not in ROLE_LEVEL:
            raise RuntimeError(f"API_KEYS entry {item!r} must look like key:role with role in {list(ROLE_LEVEL)}")
        keys[key] = role
    return keys


def authenticate(key: str | None = Security(api_key_header)) -> str:
    if not key:
        raise HTTPException(
            401, "Missing API key. Send it in the X-API-Key header.", headers={"WWW-Authenticate": "ApiKey"}
        )
    role = None
    for known, known_role in load_keys().items():
        if secrets.compare_digest(known.encode(), key.encode()):     # constant-time comparison
            role = known_role
    if role is None:
        raise HTTPException(401, "Invalid API key.", headers={"WWW-Authenticate": "ApiKey"})
    return role


def require(minimum: str):
    """Dependency factory: require(\"analyst\") lets analysts and admins in, and turns viewers away."""
    
    def dependency(role: str = Depends(authenticate)) -> str:
        if ROLE_LEVEL[role] < ROLE_LEVEL[minimum]:
            raise HTTPException(403, f"This action needs the '{minimum}' role; your key has the '{role}' role.")
        return role
    return dependency

