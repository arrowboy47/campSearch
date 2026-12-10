from limits import RateLimiter, ForecastCache


class Clock:
    now = 0.0

    def __call__(self):
        return self.now


def test_rate_limiter_blocks_at_limit_and_recovers():
    clock = Clock()
    limiter = RateLimiter(limit=2, window=60, clock=clock)
    limiter.hit("a")
    assert not limiter.blocked("a")
    limiter.hit("a")
    assert limiter.blocked("a")
    assert not limiter.blocked("b")
    clock.now = 61
    assert not limiter.blocked("a")


def test_forecast_cache_reuses_and_respects_budget():
    calls = []

    def fetch(lat, lon, day):
        calls.append(day)
        return {"day": day}

    cache = ForecastCache(ttl=60, daily_budget=2, clock=Clock())
    assert cache.get(fetch, 38.001, -120.0, 1) == {"day": 1}
    assert cache.get(fetch, 38.002, -120.0, 1) == {"day": 1}
    assert calls == [1]
    cache.get(fetch, 38.0, -120.0, 2)
    assert cache.get(fetch, 38.0, -120.0, 3) is None
    assert calls == [1, 2]
