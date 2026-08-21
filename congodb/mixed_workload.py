import os
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from neo4j import GraphDatabase

load_dotenv()
URI = os.getenv("COGNO_URI")
USER = os.getenv("COGNO_USER")
PASSWORD = os.getenv("COGNO_PASSWORD")

CONCURRENCY = 20  # Number of simulated clients
DURATION = 30     # How many seconds to sustain the workload

def mixed_transaction(driver, node_ids):
    """Performs a random read or write operation to simulate mixed traffic."""
    node_id = random.choice(node_ids)
    is_write = random.random() < 0.2  # 20% writes, 80% reads
    
    with driver.session() as session:
        if is_write:
            # Simple write: update a timestamp property
            query = "MATCH (n:User {id: $id}) SET n.last_seen = timestamp()"
            session.run(query, id=node_id)
        else:
            # Simple read: 1-hop lookup
            query = "MATCH (n:User {id: $id})-[:FOLLOWS]->(m) RETURN count(m)"
            session.run(query, id=node_id)
    return 1  # Return 1 to represent one completed query

def run_mixed_workload():
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    
    print("Fetching random nodes for the mixed workload...")
    with driver.session() as session:
        result = session.run("MATCH (n:User) WITH n.id AS id, rand() AS r ORDER BY r LIMIT 500 RETURN id")
        random_nodes = [record["id"] for record in result]
        
    print(f"\n--- Starting Mixed Workload ({CONCURRENCY} clients for {DURATION} seconds) ---")
    start_time = time.time()
    total_queries = 0
    
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = []
        # Keep launching queries until the time limit is reached
        while time.time() - start_time < DURATION:
            # Submit a batch of tasks
            for _ in range(CONCURRENCY):
                futures.append(executor.submit(mixed_transaction, driver, random_nodes))
            
            # Count them as they complete
            for future in as_completed(futures):
                total_queries += future.result()
            futures = [] # clear finished futures

    end_time = time.time()
    actual_duration = end_time - start_time
    qps = total_queries / actual_duration
    
    print(f"Total Queries Executed: {total_queries}")
    print(f"Actual Duration: {actual_duration:.2f} seconds")
    print(f"Throughput: {qps:.2f} Queries/Second")

    driver.close()

if __name__ == "__main__":
    run_mixed_workload()