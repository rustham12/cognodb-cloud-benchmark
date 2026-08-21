import os
import time
import random
import numpy as np
from dotenv import load_dotenv
from neo4j import GraphDatabase

# Load environment variables
load_dotenv()
URI = os.getenv("COGNO_URI")
USER = os.getenv("COGNO_USER")
PASSWORD = os.getenv("COGNO_PASSWORD")

ITERATIONS = 100
WARMUP_ITERATIONS = 10

def execute_query(session, query, params=None):
    """Executes a query and returns the latency in milliseconds."""
    start_time = time.perf_counter()
    session.run(query, parameters=params).consume()
    end_time = time.perf_counter()
    return (end_time - start_time) * 1000  # Convert to ms

def run_workload(name, driver, query, node_ids, params_key=None):
    """Runs a workload for a specified number of iterations and prints p50/p95."""
    latencies = []
    
    with driver.session() as session:
        # Warm-up phase
        for i in range(WARMUP_ITERATIONS):
            params = {params_key: random.choice(node_ids)} if params_key else {}
            execute_query(session, query, params)
            
        # Measurement phase
        for i in range(ITERATIONS):
            params = {params_key: random.choice(node_ids)} if params_key else {}
            latency = execute_query(session, query, params)
            latencies.append(latency)
            
    p50 = np.percentile(latencies, 50)
    p95 = np.percentile(latencies, 95)
    
    print(f"{name: <25} | p50: {p50:>7.2f} ms | p95: {p95:>7.2f} ms")

def run_benchmarks():
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    
    print("Fetching random start nodes for the tests...")
    with driver.session() as session:
        result = session.run("MATCH (n:User) WITH n.id AS id, rand() AS r ORDER BY r LIMIT 100 RETURN id")
        random_nodes = [record["id"] for record in result]

    print(f"\n--- Running Benchmarks ({ITERATIONS} iterations each) ---")
    
    # 1. Lookups
    query_point_lookup = "MATCH (n:User {id: $node_id}) RETURN n"
    run_workload("Point Lookup", driver, query_point_lookup, random_nodes, "node_id")

    # 2. Traversals
    query_1_hop = "MATCH (n:User {id: $node_id})-[:FOLLOWS]->(m) RETURN count(m)"
    run_workload("1-Hop Traversal", driver, query_1_hop, random_nodes, "node_id")
    
    query_2_hop = "MATCH (n:User {id: $node_id})-[:FOLLOWS*2]->(m) RETURN count(m)"
    run_workload("2-Hop Traversal", driver, query_2_hop, random_nodes, "node_id")
    
    query_3_hop = "MATCH (n:User {id: $node_id})-[:FOLLOWS*3]->(m) RETURN count(m)"
    run_workload("3-Hop Traversal", driver, query_3_hop, random_nodes, "node_id")

    # 3. Aggregations (Count/Group-by)
    # We don't need random nodes for a full graph aggregation, so we pass an empty list
    query_agg = "MATCH (n:User)-[:FOLLOWS]->(m) RETURN n.id, count(m) AS out_degree ORDER BY out_degree DESC LIMIT 10"
    run_workload("Aggregation (Group-By)", driver, query_agg, [None])

    driver.close()

if __name__ == "__main__":
    run_benchmarks()