import time
import random
import duckdb

DB_FILE = "./benchmark.duckdb"

def run_benchmarks():
    print("=== 2. RUNNING PERFORMANCE BENCHMARKS (DUCKDB) ===")
    con = duckdb.connect(DB_FILE, read_only=True)

    # Fetch sample nodes for parameterization
    start_nodes = [row[0] for row in con.execute("SELECT id FROM users LIMIT 500").fetchall()]

    print("\n[Traversals (1-Hop)]")
    latencies = []
    for _ in range(100):
        node = random.choice(start_nodes)
        t0 = time.time()
        con.execute("SELECT target FROM edges WHERE source = ?", [node]).fetchall()
        latencies.append((time.time() - t0) * 1000)
    
    latencies.sort()
    print(f"1-Hop Latency -> p50: {latencies[50]:.2f}ms | p95: {latencies[95]:.2f}ms")

    print("\n[Point Lookups]")
    lookup_latencies = []
    for _ in range(100):
        node = random.choice(start_nodes)
        t0 = time.time()
        con.execute("SELECT id FROM users WHERE id = ?", [node]).fetchall()
        lookup_latencies.append((time.time() - t0) * 1000)
    
    lookup_latencies.sort()
    print(f"Point Lookup -> p50: {lookup_latencies[50]:.2f}ms | p95: {lookup_latencies[95]:.2f}ms")
    con.close()

if __name__ == "__main__":
    run_benchmarks()