"""Layer 1: fair use. Requests per minute (slowapi) and model tokens per hour (limits), per user.

Who is the user? Behind Traefik every request seems to come from the same address, so Teller reads
the X-Halcyon-User header instead. Nobody checks that header yet: anyone can claim any name until
staff sign-in arrives in Module 9. Counters live in the gateway's memory (one replica).
Lab 86: with TELLER_AUTH_MODE=oidc the name comes from a checked sign-in token instead (identity.py).
"""
import re

from fastapi import Request
from limits import RateLimitItemPerHour
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from slowapi import Limiter

from apps.gateway.settings import settings

USER_HEADER = "X-Halcyon-User"
VALID_USER = re.compile(r"[A-Za-z0-9._-]{1,64}")


def teller_user(request: Request) -> str:
    """The caller's name from the identity header, or 'anonymous'."""
    proven = getattr(request.state, "user", None)  # Lab 86: set from a checked token (TELLER_AUTH_MODE=oidc)
    if proven:
        return proven
    user = request.headers.get(USER_HEADER, "")
    return user if VALID_USER.fullmatch(user) else "anonymous"


def is_service_account(user: str) -> bool:
    return user in settings.service_accounts


def rate_for(key: str) -> str:
    """slowapi calls this with the caller's key and gets back their tier's limit, like '10/minute'."""
    return settings.rate_service if is_service_account(key) else settings.rate_standard


limiter = Limiter(key_func=teller_user, strategy="moving-window", headers_enabled=True)

_tokens = MovingWindowRateLimiter(MemoryStorage())


def _token_quota(user: str) -> RateLimitItemPerHour:
    per_hour = settings.tokens_per_hour_service if is_service_account(user) else settings.tokens_per_hour_standard
    return RateLimitItemPerHour(per_hour)


def quota_allows(user: str, estimate: int) -> bool:
    """Is there room in this hour's token budget for about `estimate` more tokens?"""
    return _tokens.test(_token_quota(user), user, cost=max(estimate, 1))


def charge_tokens(user: str, tokens: int) -> None:
    """Take the tokens the model really used from the user's budget.

    The limits library refuses a hit bigger than what is left (and then records nothing),
    so a big answer takes whatever remains: the budget is used up either way.
    """
    quota = _token_quota(user)
    remaining = _tokens.get_window_stats(quota, user).remaining
    if remaining > 0:
        _tokens.hit(quota, user, cost=min(max(tokens, 1), remaining))
