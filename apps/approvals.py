"""Lab 65: signed approvals for the agent's most dangerous actions (shared by the agent and the trading desk).

Lab 58 trusted the words "APPROVED-BY:" anywhere in a conversation, so a planted memo could approve a trade.
Now an approval is a signed token (a JWT signed with Ed25519, algorithm "EdDSA"). Only the approver's
private key can make one, and that key never comes near the model, the agent or the cluster: it stays in
~/.halcyon/keys/ on the VM (Lab 87 moves it into a hardware security module). Everyone else holds only the
public key, which can check a signature but never make one.

A token says who approved (sub), which tool, with which arguments (args and their fingerprint), in which
conversation (thread), and it expires after 5 minutes and works once (jti).
"""
import base64
import json
import os
import time
import uuid
from pathlib import Path

import jwt
import yaml
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from apps.gateway.audit import prompt_sha256
from apps.gateway.provenance import b64u

ISSUER = "halcyon-approvals"
AUDIENCE = "trading-desk"
LIFETIME_S = 300
# The public half of each approver key, and who may approve (ConfigMap halcyon-approvers, from Lab 65)
APPROVERS_FILE = Path(os.environ.get("HALCYON_APPROVERS_FILE", "/etc/halcyon/approvers/approvers.yaml"))
USED: set[str] = set()  # token ids already spent in this process (a token works once)


class ApprovalError(Exception):
    """The token is missing, forged, expired, already used, or for something else."""


def fingerprint(args: dict) -> str:
    """The same fingerprint of the arguments the audit log has kept since Lab 51."""
    return prompt_sha256(json.dumps(args, sort_keys=True))


def sign(private, kid: str, approver: str, thread: str, tool: str, args: dict) -> str:
    now = int(time.time())
    claims = {"iss": ISSUER, "aud": AUDIENCE, "sub": approver, "iat": now, "exp": now + LIFETIME_S,
              "jti": str(uuid.uuid4()), "thread": thread, "tool": tool, "args": args,
              "args_sha256": fingerprint(args)}
    if isinstance(private, Ed25519PrivateKey):
        return jwt.encode(claims, private, algorithm="EdDSA", headers={"kid": kid})
    # Lab 87: a key inside the HSM can't be handed to PyJWT. Build the same token and let the HSM sign it.
    header = {"alg": "EdDSA", "kid": kid, "typ": "JWT"}
    signing_input = f"{b64u(json.dumps(header, separators=(',', ':')).encode())}." \
                    f"{b64u(json.dumps(claims, separators=(',', ':')).encode())}"
    return f"{signing_input}.{b64u(private.sign(signing_input.encode()))}"


def registry() -> dict:
    return yaml.safe_load(APPROVERS_FILE.read_text(encoding="utf-8"))


def public_key(kid: str) -> Ed25519PublicKey:
    keys = registry().get("keys", {})
    if kid not in keys:
        raise ApprovalError(f"unknown approver key {kid!r}")
    raw = keys[kid].encode() + b"=" * (-len(keys[kid]) % 4)  # put back the padding b64u left off
    return Ed25519PublicKey.from_public_bytes(base64.urlsafe_b64decode(raw))


def verify(token: str, tool: str, thread: str | None = None, args: dict | None = None) -> dict:
    """Check a token completely; return its claims, or raise ApprovalError saying what's wrong."""
    if not token:
        raise ApprovalError("no approval token")
    try:
        kid = jwt.get_unverified_header(token).get("kid", "")
        claims = jwt.decode(token, public_key(kid), algorithms=["EdDSA"], audience=AUDIENCE, issuer=ISSUER,
                            options={"require": ["exp", "iat", "jti", "sub"]})
    except jwt.PyJWTError as exc:
        raise ApprovalError(f"invalid token: {exc}") from exc
    if claims["sub"] not in registry().get("approvers", []):
        raise ApprovalError(f"{claims['sub']} may not approve")
    if claims.get("tool") != tool:
        raise ApprovalError(f"token is for {claims.get('tool')!r}, not {tool!r}")
    if thread is not None and claims.get("thread") != thread:
        raise ApprovalError("token belongs to another conversation")
    if args is not None and claims.get("args_sha256") != fingerprint(args):
        raise ApprovalError("token was signed for different arguments")
    if claims["jti"] in USED:
        raise ApprovalError("token already used")
    USED.add(claims["jti"])
    return claims


def public_text(private: Ed25519PrivateKey) -> str:
    return b64u(private.public_key().public_bytes_raw())
