import os
import time
import random
import numpy as np
from dotenv import load_dotenv
from arango import ArangoClient

# Load environment variables
load_dotenv("../.env")
URL = os.getenv("ARANGO_URL")
USER = os.getenv("ARANGO_USER")
PASSWORD = os.getenv("ARANGO_PASSWORD")
DB_NAME = os.getenv("ARANGO_DB_NAME", "_system")

ITERATIONS = 100
WARMUP_ITERATIONS = 10

def execute_query(db, query, bind_vars=None):
    """Executes a query and returns the latency in milliseconds."""
    start_time = time.perf_counter()
    cursor = db.aql.execute(query, bind_vars=bind_vars)
    # Exhaust the cursor to ensure the query is fully processed
    list(cursor)
    end_time = time.perf_counter()
    return (end_time - start_time) * 1000

def run_workload(name, db, query, node_ids, params_key=None):
    """Runs a workload for a specified number of iterations and prints p50/p95."""
    latencies = []
    
    # Warm-up phase
    for i in range(WARMUP_ITERATIONS):
        bind_vars = {params_key: random.choice(node_ids)} if params_key else {}
        execute_query(db, query, bind_vars)
        
    # Measurement phase
    for i in range(ITERATIONS):
        bind_vars = {params_key: random.choice(node_ids)} if params_key else {}
        latency = execute_query(db, query, bind_vars)
        latencies.append(latency)
        
    p50 = np.percentile(latencies, 50)
    p95 = np.percentile(latencies, 95)
    
    print(f"{name: <25} | p50: {p50:>7.2f} ms | p95: {p95:>7.2f} ms")

def run_benchmarks():
    client = ArangoClient(hosts=URL)
    db = client.db(DB_NAME, username=USER, password=PASSWORD)
    
    print("Fetching random start nodes for the tests...")
    # Fetch random keys to use as starting points
    cursor = db.aql.execute("FOR u IN Users SORT RAND() LIMIT 100 RETURN u._key")
    random_nodes = [doc for doc in cursor]

    print(f"\n--- Running Benchmarks ({ITERATIONS} iterations each) ---")
    
    # 1. Lookups
    query_point_lookup = "FOR u IN Users FILTER u._key == @node_id RETURN u"
    run_workload("Point Lookup", db, query_point_lookup, random_nodes, "node_id")

    # 2. Traversals
    query_1_hop = "RETURN COUNT(FOR v IN 1..1 OUTBOUND CONCAT('Users/', @node_id) Follows RETURN 1)"
    run_workload("1-Hop Traversal", db, query_1_hop, random_nodes, "node_id")
    
    query_2_hop = "RETURN COUNT(FOR v IN 2..2 OUTBOUND CONCAT('Users/', @node_id) Follows RETURN 1)"
    run_workload("2-Hop Traversal", db, query_2_hop, random_nodes, "node_id")
    
    query_3_hop = "RETURN COUNT(FOR v IN 3..3 OUTBOUND CONCAT('Users/', @node_id) Follows RETURN 1)"
    run_workload("3-Hop Traversal", db, query_3_hop, random_nodes, "node_id")

    # 3. Aggregations (Group-By)
    query_agg = """
    FOR e IN Follows 
    COLLECT from_node = e._from WITH COUNT INTO out_degree 
    SORT out_degree DESC LIMIT 10 
    RETURN {id: from_node, out_degree: out_degree}
    """
    run_workload("Aggregation (Group-By)", db, query_agg, [None])

if __name__ == "__main__":
    run_benchmarks()