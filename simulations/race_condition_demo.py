
import threading

from concurrent.futures import ThreadPoolExecutor


class SharedCounter:

    def __init__(self):
        self.value = 0
        self.lock = threading.Lock()

    def increment_unprotected(self, barrier):

        current = self.value

        barrier.wait()

        self.value = current + 1

    def increment_protected(self):

        with self.lock:
            self.value += 1


def demonstrate_race_condition():

    counter = SharedCounter()
    barrier = threading.Barrier(2)

    with ThreadPoolExecutor(max_workers=2) as executor:

        first = executor.submit(
            counter.increment_unprotected,
            barrier
        )

        second = executor.submit(
            counter.increment_unprotected,
            barrier
        )

        first.result()
        second.result()

    return counter.value


def demonstrate_protection():

    counter = SharedCounter()

    with ThreadPoolExecutor(max_workers=2) as executor:

        first = executor.submit(
            counter.increment_protected
        )

        second = executor.submit(
            counter.increment_protected
        )

        first.result()
        second.result()

    return counter.value


def main():

    expected = 2

    vulnerable_result = demonstrate_race_condition()
    protected_result = demonstrate_protection()

    print("=" * 60)
    print("NEXAWALLET CONCURRENCY RESEARCH LAB")
    print("=" * 60)

    print("\nTEST 1: UNPROTECTED SHARED COUNTER")
    print(f"Expected result: {expected}")
    print(f"Actual result: {vulnerable_result}")
    print(f"Lost updates: {expected - vulnerable_result}")

    print("\nTEST 2: PROTECTED SHARED COUNTER")
    print(f"Expected result: {expected}")
    print(f"Actual result: {protected_result}")
    print(f"Lost updates: {expected - protected_result}")

    print("\nASSESSMENT SUMMARY")

    print(
        "Race condition demonstrated:",
        "YES" if vulnerable_result != expected else "NO"
    )

    print(
        "Concurrency protection verified:",
        "YES" if protected_result == expected else "NO"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()

