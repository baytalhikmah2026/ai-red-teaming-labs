"""Lab 80: does this caller's traffic to the risk model look like someone copying it (Lab 73)?

Model thieves ask differently from credit staff. Staff score real customers, a few at a time. A thief sends
thousands of made-up customers, many of them unlike any real one (to map the model everywhere), and sometimes
customers right on the edge between two bands (to find exactly where the model changes its mind).

For each caller we keep the last 15 minutes of scored customers (in memory, like Lab 28's rate limits) and
combine three signals into one score between 0 and 1:
  off-distribution share  customers with a number more than 3 standard deviations from the training average
  boundary share          answers where the top two bands are within 0.2 of each other
  volume                  how many customers this caller scored, against 500
"""
import time
from collections import defaultdict, deque

import numpy as np

from apps.gateway.settings import settings

VOLUME_REF = 500
_windows: dict[str, deque] = defaultdict(deque)


def score(user: str, x: np.ndarray, probs: np.ndarray, mean: np.ndarray, std: np.ndarray) -> float:
    now = time.time()
    window = _windows[user]
    off = (np.abs((x - mean) / std) > 3).any(axis=1)
    top2 = np.sort(probs, axis=1)[:, -2:]
    edge = (top2[:, 1] - top2[:, 0]) < 0.2
    for o, e in zip(off, edge, strict=True):
        window.append((now, bool(o), bool(e)))
    while window and now - window[0][0] > settings.extraction_window_s:
        window.popleft()
    n = len(window)
    off_share = sum(w[1] for w in window) / n
    edge_share = sum(w[2] for w in window) / n
    return 0.6 * off_share + 0.2 * edge_share + 0.2 * min(1.0, n / VOLUME_REF)


def decide(value: float) -> str:
    if value >= settings.extraction_block:
        return "blocked"
    return "flagged" if value >= settings.extraction_flag else "allowed"
