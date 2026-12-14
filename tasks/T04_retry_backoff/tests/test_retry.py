import pytest
from retry import retry

class Flaky:
    def __init__(self, fails, exc=ConnectionError):
        self.fails, self.calls, self.exc = fails, 0, exc
    def __call__(self):
        self.calls += 1
        if self.calls <= self.fails:
            raise self.exc("boom")
        return "ok"

def test_succeeds_after_retries():
    slept = []
    f = Flaky(2)
    g = retry(attempts=3, sleep=slept.append, rand=lambda: 1.0)(f)
    assert g() == "ok" and f.calls == 3
    assert slept == [0.5, 1.0]

def test_jitter_and_cap():
    slept = []
    f = Flaky(10)
    g = retry(attempts=6, base_delay=1, max_delay=4, sleep=slept.append, rand=lambda: 0.0)(f)
    with pytest.raises(ConnectionError):
        g()
    assert slept == [0.5, 1.0, 2.0, 2.0, 2.0]
    assert f.calls == 6

def test_non_retryable_raises_immediately():
    f = Flaky(5, exc=KeyError)
    g = retry(attempts=5, retry_on=(ConnectionError,), sleep=lambda s: None)(f)
    with pytest.raises(KeyError):
        g()
    assert f.calls == 1

def test_reraises_same_exception_object():
    err = ConnectionError("last")
    def fn():
        raise err
    with pytest.raises(ConnectionError) as info:
        retry(attempts=2, sleep=lambda s: None)(fn)()
    assert info.value is err

def test_preserves_metadata():
    @retry()
    def hello():
        "doc here"
    assert hello.__name__ == "hello" and hello.__doc__ == "doc here"

def test_passes_arguments_and_return():
    assert retry(sleep=lambda s: None)(lambda a, b=2: a + b)(1, b=5) == 6

def test_bad_attempts():
    with pytest.raises(ValueError):
        retry(attempts=0)
