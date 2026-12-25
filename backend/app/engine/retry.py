import random


def compute_retry_delay(
    attempt_count: int,
    base_delay_seconds: int = 2,
    max_delay_seconds: int = 300,
    jitter: bool = True,
) -> int:
    """Compute exponential backoff delay with optional equal jitter."""
    exp_delay = min(base_delay_seconds * (2 ** max(attempt_count - 1, 0)), max_delay_seconds)
    if not jitter or exp_delay <= 1:
        return exp_delay
    half = exp_delay // 2
    return half + random.randint(0, exp_delay - half)
