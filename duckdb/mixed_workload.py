import time
import random
import concurrent.futures
import duckdb

DB_FILE = "./benchmark.duckdb"
CONCURRENCY_LEVELS = [1, 10, 40]
DURATION_SECONDS = 10

def worker_task(end_time):
    # DuckDB supports concurrent reads easily
    con = duckdb.connect(DB_FILE, read_only=True)
    ops = 0
    while time.time() < end_time:
        try:
            con.execute("SELECT count(*) FROM users").fetchone()
            ops += 1
        except Exception:
            pass
    con.close()
    return ops

def run_mixed_workload():
    print("=== 3. CONCURRENT WORKLOAD (DUCKDB) ===")
    for concurrency in CONCURRENCY_LEVELS:
        end_time = time.time() + DURATION_SECONDS
        total_ops = 0
        start_wall = time.time()

        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [executor.submit(worker_task, end_time) for _ in range(concurrency)]
            for future in concurrent.futures.as_completed(futures):
                total_ops += future.result()

        duration = time.time() - start_wall
        print(f"Concurrency {concurrency}: {total_ops} ops | Throughput: {total_ops / duration:.2f} queries/sec")

if __name__ == "__main__":
    run_mixed_workload()