import os
import time
import random
import requests
from dotenv import load_dotenv

load_dotenv()
URL = os.getenv("ARCADE_URL", "http://localhost:2480")
DB = os.getenv("ARCADE_DB", "cognodb_benchmark")
USER = os.getenv("ARCADE_USER", "root")
PWD = os.getenv("ARCADE_PASSWORD", "benchpassword")

session = requests.Session()
session.auth = (USER, PWD)

def arcade_query(command, language="cypher"):
    res = session.post(
        f"{URL}/api/v1/command/{DB}",
        json={"language": language, "command": command}
    )
    return res.json()

def measure_latency(query_template, nodes, iterations=50):
    latencies = []
    # Warm-up phase
    for _ in range(5):
        try:
            arcade_query(query_template.format(node=random.choice(nodes)))
        except Exception:
            pass

    # Benchmark phase
    for _ in range(iterations):
        node = random.choice(nodes)
        t0 = time.time()
        arcade_query(query_template.format(node=node))
        t1 = time.time()
        latencies.append((t1 - t0) * 1000)

    if not latencies:
        return 0.0, 0.0
    latencies.sort()
    return latencies[int(len(latencies) * 0.50)], latencies[int(len(latencies) * 0.95)]

def run_benchmarks():
    print("=== 2. RUNNING PERFORMANCE BENCHMARKS (ARCADEDB) ===")
    
    # Use native SQL to guarantee a flat, parsable list of node IDs
    res = arcade_query("SELECT id FROM User LIMIT 200", language="sql")
    start_nodes = [row.get('id') for row in res.get('result', []) if row.get('id')]

    if not start_nodes:
        print("Error: Could not fetch start nodes. Raw response:", res)
        return

    print(f"Successfully loaded {len(start_nodes)} start nodes.")

    print("\n[Traversals]")
    q_1hop = "MATCH (u:User {{id: '{node}'}})-[:Follows]->(v:User) RETURN v.id LIMIT 20"
    p50_1, p95_1 = measure_latency(q_1hop, start_nodes, iterations=50)
    print(f"1-Hop Latency -> p50: {p50_1:.2f}ms | p95: {p95_1:.2f}ms")

    print("\n[Lookups]")
    q_lookup = "MATCH (u:User {{id: '{node}'}}) RETURN u.id"
    p50_l, p95_l = measure_latency(q_lookup, start_nodes, iterations=50)
    print(f"Point Lookup -> p50: {p50_l:.2f}ms | p95: {p95_l:.2f}ms")

if __name__ == "__main__":
    run_benchmarks()