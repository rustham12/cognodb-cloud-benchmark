import os
import time
import random
import concurrent.futures
from dotenv import load_dotenv
from falkordb import FalkorDB

load_dotenv()
HOST = os.getenv("FALKOR_HOST")
PORT = int(os.getenv("FALKOR_PORT", 6379))
USERNAME = os.getenv("FALKOR_USERNAME")
PASSWORD = os.getenv("FALKOR_PASSWORD")
GRAPH_NAME = "cognodb_benchmark"
CONCURRENCY_LEVELS = [1, 10, 40]
DURATION_SECONDS = 10

def worker_task(worker_id, end_time):
    db = FalkorDB(host=HOST, port=PORT, username=USERNAME, password=PASSWORD)
    g = db.select_graph(GRAPH_NAME)
    
    operations = 0
    while time.time() < end_time:
        try:
            if random.random() < 0.80:
                g.ro_query("MATCH (u:User) RETURN u.id LIMIT 1")
            else:
                rnd_id = f"mixed_{worker_id}_{random.randint(1, 1000)}"
                g.query(f"MERGE (:User {{id: '{rnd_id}'}})")
            operations += 1
        except Exception:
            pass
    return operations

def run_mixed_workload():
    print("=== 3. CONCURRENT MIXED WORKLOAD (FALKORDB) ===")
    for concurrency in CONCURRENCY_LEVELS:
        end_time = time.time() + DURATION_SECONDS
        total_ops = 0
        start_wall = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as executor:
            futures = [executor.submit(worker_task, i, end_time) for i in range(concurrency)]
            for future in concurrent.futures.as_completed(futures):
                total_ops += future.result()
                
        duration = time.time() - start_wall
        print(f"Concurrency {concurrency}: {total_ops} ops | Throughput: {total_ops / duration:.2f} queries/sec")

if __name__ == "__main__":
    run_mixed_workload()
    