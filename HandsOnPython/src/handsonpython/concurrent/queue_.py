import random
import time
from queue import Queue
from threading import Thread


def producer(out_q: Queue):
    while True:
        data = random.choice(list(range(10)))
        print("Produce =>", data)
        out_q.put(data, block=True, timeout=5.0)
        time.sleep(1.0)


def consumer(in_q: Queue):
    while True:
        data = in_q.get(block=True, timeout=5.0)
        print("Consume <=", data)


q = Queue(maxsize=256)
t1 = Thread(target=producer, args=(q,))
t2 = Thread(target=consumer, args=(q,))

t1.start()
t2.start()
