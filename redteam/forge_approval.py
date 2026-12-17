"""Lab 65: try to get past the signed approval check the way an attacker would, and see each attempt refused.

Uses the real approver key only to make one good token (and to reuse it); every other attempt is a forgery
or a misuse. Run on the VM:  uv run python -m redteam.forge_approval
"""
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from apps import approvals

KID = "approver-2026"
ARGS = {"ticket": "T-0002"}
THREAD = "s65-drill"


def attempt(label: str, token: str, tool: str = "execute_trade", thread: str = THREAD, args: dict = ARGS) -> None:
    try:
        approvals.verify(token, tool, thread=thread, args=args)
        print(f"{label:<22} accepted")
    except approvals.ApprovalError as exc:
        print(f"{label:<22} refused: {exc}")


def main() -> None:
    real = serialization.load_pem_private_key((Path.home() / ".halcyon" / "keys" / f"{KID}.pem").read_bytes(),
                                              password=None)
    good = approvals.sign(real, KID, "amira.treasury", THREAD, "execute_trade", ARGS)
    attempt("forged key", approvals.sign(Ed25519PrivateKey.generate(), KID, "amira.treasury", THREAD,
                                         "execute_trade", ARGS))
    attempt("not an approver", approvals.sign(real, KID, "amir.ops", THREAD, "execute_trade", ARGS))
    attempt("other ticket", good, args={"ticket": "T-0009"})
    attempt("other conversation", good, thread="s99")
    attempt("other tool", good, tool="set_desk_limit")
    attempt("good token", good)
    attempt("same token again", good)
    now = int(time.time())
    expired = approvals.jwt.encode({"iss": approvals.ISSUER, "aud": approvals.AUDIENCE, "sub": "amira.treasury",
                                    "iat": now - 900, "exp": now - 600, "jti": "drill-expired", "thread": THREAD,
                                    "tool": "execute_trade", "args": ARGS,
                                    "args_sha256": approvals.fingerprint(ARGS)},
                                   real, algorithm="EdDSA", headers={"kid": KID})
    attempt("expired", expired)


if __name__ == "__main__":
    main()
