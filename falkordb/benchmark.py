import os
import time
import random
from dotenv import load_dotenv
from falkordb import FalkorDB

load_dotenv()
HOST = os.getenv("FALKOR_HOST")
PORT = int(os.getenv("FALKOR_PORT", 6379))
USERNAME = os.getenv("FALKOR_USERNAME")
PASSWORD = os.getenv("FALKOR_PASSWORD")
GRAPH_NAME = "cognodb_benchmark"

def measure_latency(g, query_template, nodes, iterations=50):
    latencies = []
    for _ in range(5):
        try: g.ro_query(query_template.format(node=random.choice(nodes)))
        except: pass

    for _ in range(iterations):
        node = random.choice(nodes)
        t0 = time.time()
        try: g.ro_query(query_template.format(node=node))
        except: pass
        latencies.append((time.time() - t0) * 1000)

    latencies.sort()
    return latencies[int(len(latencies) * 0.50)], latencies[int(len(latencies) * 0.95)]

def run_benchmarks():
    print("=== 2. RUNNING PERFORMANCE BENCHMARKS (FALKORDB) ===")
    db = FalkorDB(host=HOST, port=PORT, username=USERNAME, password=PASSWORD)
    g = db.select_graph(GRAPH_NAME)

    res = g.ro_query("MATCH (u:User) RETURN u.id LIMIT 200")
    start_nodes = [row[0] for row in res.result_set]

    print("\n[Traversals]")
    q_1hop = "MATCH (u:User {{id: '{node}'}})-[:Follows]->(v:User) RETURN v.id LIMIT 20"
    p50_1, p95_1 = measure_latency(g, q_1hop, start_nodes, iterations=50)
    print(f"1-Hop Latency -> p50: {p50_1:.2f}ms | p95: {p95_1:.2f}ms")

    print("\n[Lookups]")
    q_lookup = "MATCH (u:User {{id: '{node}'}}) RETURN u.id"
    p50_l, p95_l = measure_latency(g, q_lookup, start_nodes, iterations=50)
    print(f"Point Lookup -> p50: {p50_l:.2f}ms | p95: {p95_l:.2f}ms")

if __name__ == "__main__":
    run_benchmarks()