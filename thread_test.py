import time
import statistics
import csv
import os
import platform
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor

# ---------- Tasks ----------
def cpu_task(n):
    """CPU-bound: sum of squares."""
    total = 0
    for i in range(n):
        total += i * i
    return total

def io_task(seconds):
    """I/O-bound stand-in: waiting (like waiting for a network reply)."""
    time.sleep(seconds)

# ---------- Settings ----------
TOTAL_CPU = 20_000_000   # total CPU work, split equally among workers
IO_JOBS = 8              # number of waiting jobs
IO_DELAY = 0.25          # seconds each job waits
REPEATS = 5

# ---------- Runners ----------
def cpu_sequential():
    cpu_task(TOTAL_CPU)

def cpu_pool(executor_cls, workers):
    chunk = TOTAL_CPU // workers
    with executor_cls(max_workers=workers) as ex:
        list(ex.map(cpu_task, [chunk] * workers))

def io_sequential():
    for _ in range(IO_JOBS):
        io_task(IO_DELAY)

def io_threads(workers):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        list(ex.map(io_task, [IO_DELAY] * IO_JOBS))

def measure(func, *args):
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        func(*args)
        times.append(time.perf_counter() - start)
    return statistics.median(times), min(times), max(times)

# ---------- Main ----------
if __name__ == "__main__":   # required on Windows for multiprocessing
    print("Python:", platform.python_version(), "| OS:", platform.system(),
          "| logical CPUs reported:", os.cpu_count())

    experiments = [
        ("CPU", "sequential", 1, cpu_sequential, ()),
        ("CPU", "threads",    2, cpu_pool, (ThreadPoolExecutor, 2)),
        ("CPU", "threads",    4, cpu_pool, (ThreadPoolExecutor, 4)),
        ("CPU", "processes",  2, cpu_pool, (ProcessPoolExecutor, 2)),
        ("CPU", "processes",  4, cpu_pool, (ProcessPoolExecutor, 4)),
        ("IO",  "sequential", 1, io_sequential, ()),
        ("IO",  "threads",    4, io_threads, (4,)),
        ("IO",  "threads",    8, io_threads, (8,)),
    ]

    baselines, rows = {}, []
    for kind, method, workers, func, args in experiments:
        med, lo, hi = measure(func, *args)
        if method == "sequential":
            baselines[kind] = med
        speedup = baselines[kind] / med
        rows.append([kind, method, workers, round(lo, 3), round(med, 3),
                     round(hi, 3), round(speedup, 2)])
        print(f"{kind:3} {method:10} workers={workers}  median={med:.3f}s  speedup={speedup:.2f}x")

    with open("results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["workload", "method", "workers", "min_s", "median_s", "max_s", "speedup"])
        w.writerows(rows)
    print("Saved results.csv")