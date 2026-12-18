"""Lab 86: who is really calling? The gateway checks the staff member's sign-in token itself.

Since Lab 28 the caller's name came from the X-Halcyon-User header, which anyone could set. With
TELLER_AUTH_MODE=oidc the gateway ignores that header and wants a token from the bank's identity provider
(Keycloak): signed by its current key, for this audience, from this issuer, not expired, for a person on a
managed device. oauth2-proxy in front signs staff in from the browser, but the gateway never trusts that
alone: a caller who goes around the proxy still needs a valid token (zero trust: check at every door).
"""
import jwt

from apps.gateway.guards.limits import VALID_USER
from apps.gateway.settings import settings

OPEN_PATHS = {"/healthz", "/metrics"}  # health checks and Prometheus (Lab 69 lets only Prometheus scrape)


class Unauthenticated(Exception):
    status_code = 401


class DeviceNotTrusted(Unauthenticated):
    status_code = 403


_jwks: jwt.PyJWKClient | None = None


def signing_keys() -> jwt.PyJWKClient:
    """Keycloak's public keys, fetched from inside the cluster and cached for five minutes."""
    global _jwks
    if _jwks is None:
        _jwks = jwt.PyJWKClient(settings.oidc_jwks_url, lifespan=300)
    return _jwks


def identify(authorization: str) -> str:
    """The user name from a valid bearer token, or an exception saying why not."""
    if not authorization.startswith("Bearer "):
        raise Unauthenticated("no token")
    token = authorization.removeprefix("Bearer ")
    try:
        key = signing_keys().get_signing_key_from_jwt(token).key
        claims = jwt.decode(token, key, algorithms=["RS256"], audience=settings.oidc_audience,
                            issuer=settings.oidc_issuer, options={"require": ["exp", "iat", "iss", "aud", "sub"]})
    except jwt.PyJWTError as exc:
        raise Unauthenticated(f"invalid token: {exc}") from None
    user = claims.get("preferred_username", "")
    if not VALID_USER.fullmatch(user):
        raise Unauthenticated("token has no usable user name")
    # Device posture (simulated): Keycloak puts people on bank-managed laptops in the managed-devices group
    if settings.managed_device_group not in (claims.get("groups") or []):
        raise DeviceNotTrusted(f"{user} is not on a managed device")
    return user
