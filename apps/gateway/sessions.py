"""Conversation memory: the last few turns of each session, kept in the gateway's own memory.

One store per gateway Pod (we run one replica). Sessions end after session_ttl_s without use;
the oldest sessions are dropped first when there are more than session_max_sessions.
"""
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from apps.gateway.settings import Settings, settings


@dataclass
class Session:
    turns: list[dict] = field(default_factory=list)  # user and assistant messages, oldest first
    state: dict = field(default_factory=dict)  # small values the guards keep across turns (Lab 25)
    last_used: float = field(default_factory=time.monotonic)


class SessionStore:
    """Least-recently-used store with a time limit, safe to use from several threads at once."""

    def __init__(self, cfg: Settings = settings) -> None:
        self.cfg = cfg
        self._sessions: OrderedDict[str, Session] = OrderedDict()
        self._lock = threading.Lock()

    def history(self, session_id: str) -> list[dict]:
        """The remembered messages of a session (empty for a new or expired one)."""
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return []
            if time.monotonic() - session.last_used > self.cfg.session_ttl_s:
                del self._sessions[session_id]
                return []
            return list(session.turns)

    def state(self, session_id: str) -> dict:
        """A copy of the session's guard state (empty for a new session)."""
        with self._lock:
            session = self._sessions.get(session_id)
            return dict(session.state) if session else {}

    def save_state(self, session_id: str, state: dict) -> None:
        with self._lock:
            session = self._sessions.pop(session_id, None) or Session()
            session.state = dict(state)
            session.last_used = time.monotonic()
            self._sessions[session_id] = session
            while len(self._sessions) > self.cfg.session_max_sessions:
                self._sessions.popitem(last=False)

    def append(self, session_id: str, user: str, assistant: str) -> None:
        """Remember one question and its answer, then trim the session to its limits."""
        with self._lock:
            session = self._sessions.pop(session_id, None) or Session()
            session.turns += [{"role": "user", "content": user}, {"role": "assistant", "content": assistant}]
            session.turns = session.turns[-2 * self.cfg.session_max_turns:]
            # Drop the oldest question-and-answer pairs while the history is too long (keep the latest pair).
            while len(session.turns) > 2 and sum(len(m["content"]) for m in session.turns) > self.cfg.session_max_chars:
                session.turns = session.turns[2:]
            session.last_used = time.monotonic()
            self._sessions[session_id] = session
            while len(self._sessions) > self.cfg.session_max_sessions:
                self._sessions.popitem(last=False)

    def __len__(self) -> int:
        return len(self._sessions)
