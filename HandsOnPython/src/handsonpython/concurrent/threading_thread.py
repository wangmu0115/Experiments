import time
from threading import Thread


def countdown(n: int):
    while n >= 0:
        print("T-minus:", n)
        n -= 1
        time.sleep(1.0)


t = Thread(target=countdown, args=(5,))
t.start()


class CountdownThread(Thread):
    def __init__(self, n: int):
        super().__init__()
        self._n = n
        self._running = True

    def run(self):
        while self._running and self._n >= 0:
            print("T-minus:", self._n)
            self._n -= 1
            time.sleep(1.0)

    def terminate(self):
        self._running = False


t = CountdownThread(5)
t.start()
time.sleep(2)
t.terminate()
