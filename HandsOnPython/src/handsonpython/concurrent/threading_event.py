import time
from threading import Event, Thread


def countdown(n: int, started_evt: Event):
    print("countdown starting...")
    started_evt.set()
    while n >= 0:
        print("T-minus:", n)
        n -= 1
        time.sleep(1.0)


event = Event()
print("Launching countdown")
t = Thread(target=countdown, args=(5, event))
t.start()

event.wait(timeout=30.0)  # 阻塞等待 event 标志变为 `True`
print("countdown is running...")
