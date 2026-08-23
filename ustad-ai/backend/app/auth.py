import json
import logging
import os
from uuid import UUID

from dotenv import load_dotenv
import jwt
from jwt import PyJWKClient, PyJWKSet
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

load_dotenv()

logger = logging.getLogger(__name__)
security = HTTPBearer(auto_error=False)


SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")

if not SUPABASE_URL:
    raise RuntimeError(
        "SUPABASE_URL is not configured"
    )

JWKS_URL = (
    f"{SUPABASE_URL}/auth/v1/.well-known/jwks.json"
)
SUPABASE_ISSUER = f"{SUPABASE_URL}/auth/v1"
SUPABASE_AUDIENCES = tuple(
    audience.strip()
    for audience in os.getenv("SUPABASE_JWT_AUDIENCE", "").split(",")
    if audience.strip()
)
ALLOWED_JWT_ALGORITHMS = ("RS256", "ES256")


def _load_local_signing_keys(raw_jwks: str) -> dict:
    try:
        document = json.loads(raw_jwks)
        if not isinstance(document, dict) or not isinstance(document.get("keys"), list):
            raise ValueError("JWKS must be an object containing a keys array")
        jwk_set = PyJWKSet.from_dict(document)
    except (json.JSONDecodeError, jwt.PyJWKError, TypeError, ValueError) as exc:
        raise RuntimeError("SUPABASE_JWKS is malformed") from exc

    signing_keys = {}
    for key in jwk_set.keys:
        kid = key.key_id
        if not isinstance(kid, str) or not kid:
            raise RuntimeError("SUPABASE_JWKS contains a key without a valid kid")
        if key.algorithm_name not in ALLOWED_JWT_ALGORITHMS:
            raise RuntimeError("SUPABASE_JWKS contains an unsupported signing algorithm")
        if kid in signing_keys:
            raise RuntimeError("SUPABASE_JWKS contains duplicate kid values")
        signing_keys[kid] = key

    return signing_keys


raw_local_jwks = os.getenv("SUPABASE_JWKS")
local_signing_keys = (
    _load_local_signing_keys(raw_local_jwks)
    if raw_local_jwks is not None
    else None
)

if local_signing_keys is not None:
    logger.warning("JWT key source: local JWKS")
    jwks_client = None
else:
    logger.warning("JWT key source: remote JWKS")
    jwks_client = PyJWKClient(JWKS_URL, cache_keys=True, lifespan=300)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=401,
        detail="Invalid authentication token",
    )


def _has_valid_audience_claim(payload: dict) -> bool:
    audience = payload.get("aud")
    if isinstance(audience, str):
        return bool(audience.strip())
    if isinstance(audience, list):
        return bool(audience) and all(
            isinstance(item, str) and bool(item.strip()) for item in audience
        )
    return False


def _get_signing_key(token: str):
    if local_signing_keys is None:
        return jwks_client.get_signing_key_from_jwt(token).key

    header = jwt.get_unverified_header(token)
    kid = header.get("kid")
    algorithm = header.get("alg")
    if algorithm not in ALLOWED_JWT_ALGORITHMS:
        raise jwt.InvalidAlgorithmError("JWT uses an unsupported signing algorithm")
    if not isinstance(kid, str) or kid not in local_signing_keys:
        raise jwt.InvalidTokenError("JWT references an unknown signing key")

    signing_key = local_signing_keys[kid]
    if signing_key.algorithm_name != algorithm:
        raise jwt.InvalidAlgorithmError("JWT algorithm does not match its signing key")
    return signing_key.key


def _get_issuer_for_diagnostic(token: str, signing_key) -> str:
    try:
        diagnostic_payload = jwt.decode(
            token,
            signing_key,
            algorithms=ALLOWED_JWT_ALGORITHMS,
            options={
                "verify_aud": False,
                "verify_iss": False,
            },
        )
    except jwt.InvalidTokenError:
        return "<unavailable>"

    issuer = diagnostic_payload.get("iss")
    return issuer if isinstance(issuer, str) else "<missing or malformed>"


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
):
    if credentials is None:
        raise _unauthorized()
    token = credentials.credentials

    try:
        signing_key = _get_signing_key(token)
        payload = jwt.decode(
            token,
            signing_key,
            algorithms=ALLOWED_JWT_ALGORITHMS,
            audience=SUPABASE_AUDIENCES or None,
            issuer=SUPABASE_ISSUER,
            options={
                "require": ["sub", "exp", "iss", "aud", "role"],
                "verify_aud": bool(SUPABASE_AUDIENCES),
            },
        )

        user_id = payload.get("sub")

        if not _has_valid_audience_claim(payload):
            logger.warning("JWT rejected: malformed audience claim")
            raise _unauthorized()

        if payload.get("role") != "authenticated":
            logger.warning("JWT rejected: token does not have the authenticated role")
            raise _unauthorized()

        try:
            normalized_user_id = str(UUID(user_id))
        except (TypeError, ValueError, AttributeError):
            logger.warning("JWT rejected: sub claim is not a UUID")
            raise _unauthorized()

        return {
            "id": normalized_user_id,
            "email": payload.get("email"),
        }

    except jwt.ExpiredSignatureError:
        logger.info("JWT rejected: token has expired")
        raise _unauthorized()
    except jwt.InvalidIssuerError:
        logger.warning(
            "JWT issuer mismatch: expected=%r actual=%r",
            SUPABASE_ISSUER,
            _get_issuer_for_diagnostic(token, signing_key),
        )
        raise _unauthorized()
    except jwt.InvalidAudienceError:
        logger.warning("JWT rejected: audience does not match SUPABASE_JWT_AUDIENCE")
        raise _unauthorized()
    except jwt.InvalidSignatureError:
        logger.warning("JWT rejected: signature verification failed")
        raise _unauthorized()
    except jwt.PyJWKClientError:
        logger.exception("JWT rejected: unable to resolve signing key from Supabase JWKS")
        raise _unauthorized()
    except jwt.MissingRequiredClaimError as exc:
        logger.warning("JWT rejected: required claim is missing (%s)", exc.claim)
        raise _unauthorized()
    except jwt.InvalidTokenError:
        logger.warning("JWT rejected: token or claims are malformed")
        raise _unauthorized()
