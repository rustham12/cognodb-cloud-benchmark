import os
import time
import random
from concurrent.futures import ThreadPoolExecutor, as_completed
from dotenv import load_dotenv
from arango import ArangoClient

# Load environment variables
load_dotenv("../.env")
URL = os.getenv("ARANGO_URL")
USER = os.getenv("ARANGO_USER")
PASSWORD = os.getenv("ARANGO_PASSWORD")
DB_NAME = os.getenv("ARANGO_DB_NAME", "_system")

CONCURRENCY = 20  # Number of simulated clients
DURATION = 30     # How many seconds to sustain the workload

def mixed_transaction(db, node_ids):
    """Performs a random read or write operation to simulate mixed traffic."""
    node_id = random.choice(node_ids)
    is_write = random.random() < 0.2  # 20% writes, 80% reads
    
    if is_write:
        # Simple write: update a timestamp property
        query = "UPDATE { _key: @id } WITH { last_seen: DATE_NOW() } IN Users"
        db.aql.execute(query, bind_vars={'id': node_id})
    else:
        # Simple read: 1-hop lookup
        query = "RETURN COUNT(FOR v IN 1..1 OUTBOUND CONCAT('Users/', @id) Follows RETURN 1)"
        db.aql.execute(query, bind_vars={'id': node_id})
    return 1  # Return 1 to represent one completed query

def run_mixed_workload():
    client = ArangoClient(hosts=URL)
    db = client.db(DB_NAME, username=USER, password=PASSWORD)
    
    print("Fetching random nodes for the mixed workload...")
    cursor = db.aql.execute("FOR u IN Users SORT RAND() LIMIT 500 RETURN u._key")
    random_nodes = [doc for doc in cursor]
        
    print(f"\n--- Starting Mixed Workload ({CONCURRENCY} clients for {DURATION} seconds) ---")
    start_time = time.time()
    total_queries = 0
    
    with ThreadPoolExecutor(max_workers=CONCURRENCY) as executor:
        futures = []
        # Keep launching queries until the time limit is reached
        while time.time() - start_time < DURATION:
            # Submit a batch of tasks
            for _ in range(CONCURRENCY):
                futures.append(executor.submit(mixed_transaction, db, random_nodes))
            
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

if __name__ == "__main__":
    run_mixed_workload()