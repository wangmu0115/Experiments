import time
from threading import Thread


def countdown(n: int, name: str):
    while n > 0:
        print(f"{name} T-minus:", n)
        n -= 1
        time.sleep(2)


task1 = Thread(target=countdown, args=(10, "Task01"))
task2 = Thread(target=countdown, args=(10, "Task02"))
task1.start()
task2.start()
print("Thread Started.")
task1.join()
task2.join()
print("Thread Done.")
