import threading


class SharedCounter:
    def __init__(self, init_value: int = 0):
        self._value = init_value
        self._lock = threading.RLock()

    def incr(self, delta: int = 1):
        with self._lock:
            self._value += delta

    def decr(self, delta: int = 1):
        with self._lock:
            if self._value <= 0:
                return False
            self._decr(delta=delta)
            return True

    def _decr(self, delta: int = 1):
        with self._lock:
            self._value -= delta

        # 第一次获取 RLock
        # 同一线程在 `_decr()` 中第二次获取 RLock
