from app.engine.retry import compute_retry_delay


def test_retry_delay_without_jitter_is_exponential() -> None:
    assert compute_retry_delay(1, base_delay_seconds=2, jitter=False) == 2
    assert compute_retry_delay(2, base_delay_seconds=2, jitter=False) == 4
    assert compute_retry_delay(3, base_delay_seconds=2, jitter=False) == 8


def test_retry_delay_respects_max_delay() -> None:
    assert compute_retry_delay(20, base_delay_seconds=2, max_delay_seconds=300, jitter=False) == 300


def test_retry_delay_with_jitter_within_bounds() -> None:
    for _ in range(20):
        delay = compute_retry_delay(3, base_delay_seconds=2, max_delay_seconds=300, jitter=True)
        assert 4 <= delay <= 8
