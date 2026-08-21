import os
import time
import pandas as pd
from dotenv import load_dotenv
from falkordb import FalkorDB

load_dotenv()
HOST = os.getenv("FALKOR_HOST")
PORT = int(os.getenv("FALKOR_PORT", 6379))
USERNAME = os.getenv("FALKOR_USERNAME")
PASSWORD = os.getenv("FALKOR_PASSWORD")
GRAPH_NAME = "cognodb_benchmark"

def ingest_data():
    print("=== 1. DATA LOADING & INGESTION (FALKORDB) ===")
    db = FalkorDB(host=HOST, port=PORT, username=USERNAME, password=PASSWORD)
    g = db.select_graph(GRAPH_NAME)
    
    # Reset graph and create index
    try: g.delete()
    except: pass
    g = db.select_graph(GRAPH_NAME)
    g.query("CREATE INDEX FOR (u:User) ON (u.id)")

    edges_df = pd.read_csv("../pokec_subset.csv")
    print(f"Loaded {len(edges_df)} relationships from CSV.")

    start_time = time.time()
    
    nodes_batch = set()
    edges_batch = []
    edges_processed = 0

    for _, row in edges_df.iterrows():
        nodes_batch.add(str(row['source']))
        nodes_batch.add(str(row['target']))
        # Use lists instead of tuples for proper Cypher array parsing
        edges_batch.append([str(row['source']), str(row['target'])])

        if len(edges_batch) >= 2000:
            # Safely pass variables using the `params` dictionary
            g.query("UNWIND $nodes AS id MERGE (u:User {id: id})", params={"nodes": list(nodes_batch)})
            
            g.query("""
                UNWIND $pairs AS pair
                MATCH (a:User {id: pair[0]}), (b:User {id: pair[1]})
                CREATE (a)-[:Follows]->(b)
            """, params={"pairs": edges_batch})
            
            edges_processed += len(edges_batch)
            nodes_batch.clear()
            edges_batch.clear()
            
            if edges_processed % 10000 == 0:
                print(f"Processed {edges_processed} relationships...")

    # Flush the remaining items in the batch
    if edges_batch:
        g.query("UNWIND $nodes AS id MERGE (u:User {id: id})", params={"nodes": list(nodes_batch)})
        g.query("""
            UNWIND $pairs AS pair
            MATCH (a:User {id: pair[0]}), (b:User {id: pair[1]})
            CREATE (a)-[:Follows]->(b)
        """, params={"pairs": edges_batch})
        edges_processed += len(edges_batch)

    total_time = time.time() - start_time
    print(f"\nTotal Wall-Clock Time: {total_time:.2f} seconds")
    print(f"Throughput (Relationships/sec): {edges_processed / total_time:.2f}")

if __name__ == "__main__":
    ingest_data()