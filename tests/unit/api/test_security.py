"""Unit tests for API-key verification and the rate limiter."""

from __future__ import annotations

import pytest

from eka.api.security import RateLimiter, verify_api_key


@pytest.mark.unit
def test_verify_api_key_open_when_no_keys() -> None:
    assert verify_api_key(None, []) is True
    assert verify_api_key("whatever", []) is True


@pytest.mark.unit
def test_verify_api_key_enforced() -> None:
    allowed = ["k1", "k2"]
    assert verify_api_key("k1", allowed) is True
    assert verify_api_key("bad", allowed) is False
    assert verify_api_key(None, allowed) is False


@pytest.mark.unit
def test_rate_limiter_disabled_allows_everything() -> None:
    limiter = RateLimiter(0)
    assert limiter.enabled is False
    assert all(limiter.allow("k") for _ in range(100))


@pytest.mark.unit
def test_rate_limiter_enforces_window() -> None:
    limiter = RateLimiter(2)
    assert limiter.allow("k", now=1000.0) is True
    assert limiter.allow("k", now=1000.1) is True
    assert limiter.allow("k", now=1000.2) is False  # third within the window
    # After the 60s window slides, requests are allowed again.
    assert limiter.allow("k", now=1061.0) is True


@pytest.mark.unit
def test_rate_limiter_is_per_key() -> None:
    limiter = RateLimiter(1)
    assert limiter.allow("a", now=1.0) is True
    assert limiter.allow("b", now=1.0) is True
    assert limiter.allow("a", now=1.0) is False
