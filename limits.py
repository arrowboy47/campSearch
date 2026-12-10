"""Small in-memory guards for the public deployment.

Each gunicorn worker keeps its own counts, so the real ceilings are the
configured numbers times the worker count. That is enough to stop a crawler or a
password guesser without adding a service to run.
"""

import time
from datetime import date


class RateLimiter:
    """At most `limit` hits per key within a sliding `window` of seconds."""

    def __init__(self, limit, window, clock=time.monotonic):
        self.limit, self.window, self.clock = limit, window, clock
        self._hits = {}

    def _recent(self, key):
        cutoff = self.clock() - self.window
        hits = [t for t in self._hits.get(key, []) if t > cutoff]
        if hits:
            self._hits[key] = hits
        else:
            self._hits.pop(key, None)
        return hits

    def blocked(self, key):
        return len(self._recent(key)) >= self.limit

    def hit(self, key):
        if len(self._hits) > 10_000:  # bound memory against random keys
            self._hits.clear()
        self._hits[key] = self._recent(key) + [self.clock()]

    def reset(self, key):
        self._hits.pop(key, None)


class ForecastCache:
    """Cache weather lookups and cap how many reach the paid API each day.

    A campsite page asks for seven days, so without this every page view or
    crawler visit is seven API calls.
    """

    def __init__(self, ttl, daily_budget, clock=time.monotonic):
        self.ttl, self.daily_budget, self.clock = ttl, daily_budget, clock
        self._cache = {}
        self._day, self._used = None, 0

    def get(self, fetch, lat, lon, day):
        """`fetch(lat, lon, day)`, cached. None once today's budget is spent."""
        key = (round(float(lat), 2), round(float(lon), 2), day)
        now = self.clock()
        stored = self._cache.get(key)
        if stored and now - stored[0] < self.ttl:
            return stored[1]

        today = date.today()
        if today != self._day:
            self._day, self._used = today, 0
        if self._used >= self.daily_budget:
            return None
        self._used += 1

        value = fetch(lat, lon, day)
        if len(self._cache) > 5_000:
            self._cache.clear()
        self._cache[key] = (now, value)
        return value
