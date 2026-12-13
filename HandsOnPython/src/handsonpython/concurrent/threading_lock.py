import threading


class SharedCounter:  # shared by multiple threads
    def __init__(self, init_value: int = 0):
        self._value = init_value
        self._lock = threading.Lock()

    def incr(self, delta: int = 1):
        # `Lock` 支持上下文管理器协议
        with self._lock:
            self._value += delta
        # 显式获取和释放锁
        # self._value_lock.acquire(blocking=True)
        # self._value += delta
        # self._value_lock.release()

    def decr(self, delta: int = 1):
        with self._lock:
            self._value -= delta
