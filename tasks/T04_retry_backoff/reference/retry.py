import functools
import random
import time


def retry(attempts=3, base_delay=0.5, max_delay=8.0, retry_on=(Exception,), sleep=time.sleep, rand=random.random):
    if attempts < 1:
        raise ValueError("attempts must be >= 1")

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for n in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except retry_on:
                    if n == attempts:
                        raise
                    delay = min(max_delay, base_delay * 2 ** (n - 1)) * (0.5 + rand() / 2)
                    sleep(delay)
        return wrapper
    return decorator
