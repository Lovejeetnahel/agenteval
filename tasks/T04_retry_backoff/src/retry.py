import random
import time


def retry(attempts=3, base_delay=0.5, max_delay=8.0, retry_on=(Exception,), sleep=time.sleep, rand=random.random):
    def decorator(fn):
        return fn
    return decorator
